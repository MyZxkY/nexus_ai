//! Optional Rust acceleration primitives for NEXUS AI.
//! The Python application remains the runtime fallback when the extension is unavailable.

use pyo3::prelude::*;

use std::collections::{HashMap, HashSet};

const STOPWORDS: &[&str] = &[
    "yang", "dan", "atau", "untuk", "dari", "dengan", "pada", "dalam",
    "adalah", "ini", "itu", "saya", "aku", "kamu", "anda", "tolong",
    "jelaskan", "tentang", "buat", "apa", "bagaimana", "mengapa",
    "the", "this", "that", "with", "from", "what", "when", "where", "which",
];


/// Validate an upload size before expensive parsing. Zero-byte files are rejected.
pub fn validate_upload_size(size_bytes: u64, max_bytes: u64) -> bool {
    size_bytes > 0 && size_bytes <= max_bytes
}

/// Accept only a plain filename; reject traversal, separators, control characters,
/// and names that become empty after trimming.
pub fn validate_filename(filename: &str) -> bool {
    let name = filename.trim();
    !name.is_empty()
        && name.len() <= 180
        && name != "."
        && name != ".."
        && !name.contains('/')
        && !name.contains('\\')
        && !name.chars().any(char::is_control)
        && !name.contains("..")
}

#[derive(Debug, Clone, PartialEq)]
pub struct RankedChunk {
    pub score: f64,
    pub document: String,
    pub index: usize,
    pub text: String,
}

/// Normalize Indonesian/English text into bounded alphanumeric tokens.
pub fn tokenize(input: &str) -> Vec<String> {
    input
        .chars()
        .map(|c| if c.is_alphanumeric() || c == '_' { c.to_ascii_lowercase() } else { ' ' })
        .collect::<String>()
        .split_whitespace()
        .filter(|token| token.chars().count() >= 2)
        .take(20_000)
        .map(str::to_owned)
        .collect()
}

/// Rank Knowledge Base chunks using a lightweight BM25-style lexical score.
/// Input sizes are bounded to keep CPU and memory use predictable.
pub fn rank_chunks(query: &str, documents: &[(String, Vec<String>)], limit: usize) -> Vec<RankedChunk> {
    let query_terms: Vec<String> = tokenize(query)
        .into_iter()
        .filter(|term| !STOPWORDS.contains(&term.as_str()))
        .collect();
    if query_terms.is_empty() || documents.is_empty() {
        return Vec::new();
    }

    let mut candidates: Vec<(String, usize, String, Vec<String>)> = Vec::new();
    for (name, chunks) in documents.iter().take(500) {
        for (index, chunk) in chunks.iter().take(500).enumerate() {
            let bounded = chunk.chars().take(1_200).collect::<String>();
            let tokens = tokenize(&bounded);
            if !tokens.is_empty() {
                candidates.push((name.chars().take(120).collect(), index, bounded, tokens));
            }
            if candidates.len() >= 10_000 { break; }
        }
        if candidates.len() >= 10_000 { break; }
    }
    if candidates.is_empty() { return Vec::new(); }

    let total = candidates.len() as f64;
    let average_length = (candidates.iter().map(|c| c.3.len()).sum::<usize>() as f64 / total).max(1.0);
    let unique_terms: HashSet<&str> = query_terms.iter().map(String::as_str).collect();
    let mut document_frequency: HashMap<&str, usize> = HashMap::new();
    for term in &unique_terms {
        let count = candidates.iter().filter(|candidate| candidate.3.iter().any(|t| t == term)).count();
        document_frequency.insert(term, count);
    }

    let normalized_query = query_terms.join(" ");
    let mut ranked = Vec::new();
    for (name, index, text, tokens) in candidates {
        let mut frequencies: HashMap<&str, usize> = HashMap::new();
        for token in &tokens { *frequencies.entry(token).or_insert(0) += 1; }
        let length_norm = tokens.len() as f64 / average_length;
        let mut score = 0.0;
        for term in &unique_terms {
            let frequency = *frequencies.get(term).unwrap_or(&0) as f64;
            if frequency == 0.0 { continue; }
            let df = *document_frequency.get(term).unwrap_or(&0) as f64;
            let idf = (1.0 + (total - df + 0.5) / (df + 0.5)).ln();
            score += idf * (frequency * 2.2) / (frequency + 1.2 * (0.25 + 0.75 * length_norm));
        }
        if !normalized_query.is_empty() && tokens.join(" ").contains(&normalized_query) { score += 1.5; }
        if score > 0.0 {
            let name_terms: HashSet<String> = tokenize(&name).into_iter().collect();
            score += 0.35 * unique_terms.iter().filter(|term| name_terms.contains(**term)).count() as f64;
            ranked.push(RankedChunk { score, document: name, index, text });
        }
    }

    ranked.sort_by(|a, b| b.score.total_cmp(&a.score)
        .then_with(|| a.document.to_lowercase().cmp(&b.document.to_lowercase()))
        .then_with(|| a.index.cmp(&b.index)));
    ranked.truncate(limit.clamp(1, 20));
    ranked
}

/// Validate a user-provided filename through the Rust security primitive.
#[pyfunction]
fn validate_filename_py(filename: String) -> bool {
    validate_filename(&filename)
}

/// Python bridge: accepts (document_name, chunks) pairs and returns ranked tuples.
#[pyfunction]
fn rank_chunks_py(
    query: String,
    documents: Vec<(String, Vec<String>)>,
    limit: usize,
) -> Vec<(f64, String, usize, String)> {
    rank_chunks(&query, &documents, limit)
        .into_iter()
        .map(|item| (item.score, item.document, item.index, item.text))
        .collect()
}

#[pymodule]
fn _nexus_engine(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(rank_chunks_py, module)?)?;
    module.add_function(wrap_pyfunction!(validate_filename_py, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_plain_filenames_and_rejects_traversal() {
        assert!(validate_filename("laporan-final.pdf"));
        assert!(!validate_filename("../secret.txt"));
        assert!(!validate_filename("folder\\\u005csecret.txt"));
        assert!(!validate_filename(".."));
        assert!(!validate_filename("bad\\nname.txt"));
    }

    #[test]
    fn tokenizes_indonesian_and_english_text() {
        assert_eq!(tokenize("NEXUS-AI: cepat & aman!"), vec!["nexus", "ai", "cepat", "aman"]);
    }

    #[test]
    fn ranks_relevant_chunks_and_ignores_unrelated_text() {
        let docs = vec![
            ("database.md".to_string(), vec![
                "PostgreSQL database indexing improves query performance.".to_string(),
                "A recipe for chocolate cake uses flour and cocoa.".to_string(),
            ]),
        ];
        let ranked = rank_chunks("database indexing performance", &docs, 8);
        assert_eq!(ranked.first().unwrap().text, "PostgreSQL database indexing improves query performance.");
        assert_eq!(ranked.len(), 1);
    }

    #[test]
    fn ignores_stopword_only_queries() {
        let docs = vec![("notes.txt".to_string(), vec!["NEXUS workspace".to_string()])];
        assert!(rank_chunks("yang dan untuk", &docs, 8).is_empty());
    }

    #[test]
    fn clamps_result_count_and_bounds_chunk_text() {
        let docs = vec![("notes.txt".to_string(), vec![format!("nexus {}", "word ".repeat(2_000))])];
        let ranked = rank_chunks("nexus", &docs, 100);
        assert_eq!(ranked.len(), 1);
        assert!(ranked[0].text.chars().count() <= 1_200);
    }
}
