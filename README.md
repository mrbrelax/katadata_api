# 📰 Katadata News Crawler API

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Maintenance](https://img.shields.io/badge/Maintained%3F-yes-green.svg)](https://github.com/yourusername/katadata-api/graphs/commit-activity)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](http://makeapullrequest.com)

> 🚀 Powerful REST API untuk scraping berita dari **Katadata.co.id** dan **Otomotif.katadata.co.id** dengan **full content extraction** tanpa webview!

---

## ✨ Fitur Utama

<div align="center">

| 🔥 Fitur | 📝 Deskripsi |
|----------|-------------|
| **Full Text Extraction** | Mengambil konten berita LENGKAP tanpa potongan |
| **No Webview URLs** | Tidak ada URL untuk membuka webview - pure data! |
| **Multi-Domain Support** | Mendukung Katadata Utama & Otomotif |
| **Smart Search** | Pencarian dengan multi-strategy fallback |
| **High-Quality Images** | Ekstrak semua gambar dengan caption |
| **Complete Metadata** | Title, date, author, category, tags, description |
| **Caching System** | Thread-safe cache untuk performa optimal |
| **Error Handling** | Robust error handling dengan retry mechanism |

</div>

---

## 📋 Daftar Isi

- [🚀 Quick Start](#-quick-start)
- [📚 API Endpoints](#-api-endpoints)
- [💡 Contoh Penggunaan](#-contoh-penggunaan)
- [🏗️ Arsitektur](#️-arsitektur)
- [🔧 Konfigurasi](#-konfigurasi)
- [📊 Response Format](#-response-format)
- [🎯 Kategori yang Didukung](#-kategori-yang-didukung)
- [🛠️ Development](#️-development)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🚀 Quick Start

### Prerequisites

```bash
git clone https://github.com/mrbrelax/katadata_api.git
cd katadata_api
pip install -r requirements.txt
python app.py