# BangunWeb storefront deployment

This repository can publish the official static Mitra Kit storefront independently from the Streamlit NEXUS app.

## What this does

- Downloads the official HTML template release from BangunWeb.
- Writes the storefront API URL and the public `pk_live_` publishable key into `config.js`.
- Publishes the static website to GitHub Pages when this workflow is run.
- Keeps the existing NEXUS Streamlit app and its Store AI page separate and intact.

The publishable key is designed for browser use. Never add an `sk_live_` secret key to this repository or any frontend file.

## Enable deployment

1. Open the repository **Settings → Pages**.
2. Set the build and deployment source to **GitHub Actions**.
3. Open **Actions → Deploy BangunWeb storefront → Run workflow**.
4. Wait for the workflow to finish. GitHub will show the published Pages URL in the deployment environment.
5. In the BangunWeb partner panel, open **Saluran → Website sendiri → Alamat website yang diizinkan** and register the published website address.
6. Open the Pages URL and test registration, login, package listing, QRIS top-up, balance, and AI chat.

## Important

- The storefront is a static website; it is not served from inside Streamlit. NEXUS remains at its existing Streamlit URL.
- This workflow downloads the latest official `toko-html` release at deployment time. It uses the same API URL and public key supplied in the configured ZIP.
- If GitHub Pages is disabled or the BangunWeb allowlist is not configured, the site will not be usable yet.
- No payment or AI transaction is claimed to be tested until the deployed site is exercised with a real customer account.
