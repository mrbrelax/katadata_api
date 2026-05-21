"""
Katadata News Crawler REST API - Complete Version with Search
Author: DeepSeek
Description: Full REST API for scraping Katadata.co.id news without webview URLs
Includes working search functionality
"""

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
import re
import time
import json
from urllib.parse import urljoin, urlparse, quote
from datetime import datetime
import hashlib
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Thread-safe cache
class ThreadSafeCache:
    def __init__(self, duration=600):
        self.data = {}
        self.duration = duration
        self.lock = threading.Lock()
    
    def get(self, key):
        with self.lock:
            if key in self.data:
                data, timestamp = self.data[key]
                if time.time() - timestamp < self.duration:
                    return data
        return None
    
    def set(self, key, data):
        with self.lock:
            self.data[key] = (data, time.time())
    
    def clear(self):
        with self.lock:
            self.data.clear()

cache = ThreadSafeCache(duration=600)

# Session configuration
def create_session():
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'DNT': '1'
    })
    return session

session = create_session()

# Konfigurasi lengkap
CONFIG = {
    'utama': {
        'name': 'Katadata Utama',
        'base_url': 'https://katadata.co.id',
        'search_url': 'https://katadata.co.id/search?q=',
        'categories': {
            'berita': {'name': 'Berita', 'url': 'https://katadata.co.id/berita'},
            'nasional': {'name': 'Nasional', 'url': 'https://katadata.co.id/berita/nasional'},
            'industri': {'name': 'Industri', 'url': 'https://katadata.co.id/berita/industri'},
            'internasional': {'name': 'Internasional', 'url': 'https://katadata.co.id/berita/internasional'},
            'energi': {'name': 'Energi', 'url': 'https://katadata.co.id/berita/energi'},
            'finansial': {'name': 'Finansial', 'url': 'https://katadata.co.id/finansial'},
            'makro': {'name': 'Makro', 'url': 'https://katadata.co.id/finansial/makro'},
            'keuangan': {'name': 'Keuangan', 'url': 'https://katadata.co.id/finansial/keuangan'},
            'bursa': {'name': 'Bursa', 'url': 'https://katadata.co.id/finansial/bursa'},
            'korporasi': {'name': 'Korporasi', 'url': 'https://katadata.co.id/finansial/korporasi'},
            'digital': {'name': 'Digital', 'url': 'https://katadata.co.id/digital'},
            'ecommerce': {'name': 'E-Commerce', 'url': 'https://katadata.co.id/digital/e-commerce'},
            'fintech': {'name': 'Fintech', 'url': 'https://katadata.co.id/digital/fintech'},
            'startup': {'name': 'Startup', 'url': 'https://katadata.co.id/digital/startup'},
            'gadget': {'name': 'Gadget', 'url': 'https://katadata.co.id/digital/gadget'},
            'teknologi': {'name': 'Teknologi', 'url': 'https://katadata.co.id/digital/teknologi'},
            'ekonopedia': {'name': 'Ekonopedia', 'url': 'https://katadata.co.id/ekonopedia'},
            'sejarah_ekonomi': {'name': 'Sejarah Ekonomi', 'url': 'https://katadata.co.id/ekonopedia/sejarah-ekonomi'},
            'profil': {'name': 'Profil', 'url': 'https://katadata.co.id/ekonopedia/profil'},
            'istilah_ekonomi': {'name': 'Istilah Ekonomi', 'url': 'https://katadata.co.id/ekonopedia/istilah-ekonomi'},
            'ekonomi_hijau': {'name': 'Ekonomi Hijau', 'url': 'https://katadata.co.id/ekonomi-hijau'},
            'energi_baru': {'name': 'Energi Baru', 'url': 'https://katadata.co.id/ekonomi-hijau/energi-baru'},
            'ekonomi_sirkular': {'name': 'Ekonomi Sirkular', 'url': 'https://katadata.co.id/ekonomi-hijau/ekonomi-sirkular'},
            'investasi_hijau': {'name': 'Investasi Hijau', 'url': 'https://katadata.co.id/ekonomi-hijau/investasi-hijau'},
            'jurnalisme_data': {'name': 'Jurnalisme Data', 'url': 'https://katadata.co.id/jurnalisme-data'},
            'infografik': {'name': 'Infografik', 'url': 'https://katadata.co.id/infografik'},
            'analisisdata': {'name': 'Analisis Data', 'url': 'https://katadata.co.id/analisisdata'},
            'cek_data': {'name': 'Cek Data', 'url': 'https://katadata.co.id/cek-data'},
            'indepth': {'name': 'Indepth', 'url': 'https://katadata.co.id/indepth'},
            'telaah': {'name': 'Telaah', 'url': 'https://katadata.co.id/indepth/telaah'},
            'opini': {'name': 'Opini', 'url': 'https://katadata.co.id/indepth/opini'},
            'wawancara': {'name': 'Wawancara', 'url': 'https://katadata.co.id/indepth/wawancara'},
            'laporan_khusus': {'name': 'Laporan Khusus', 'url': 'https://katadata.co.id/laporan-khusus'},
            'podcast': {'name': 'Podcast', 'url': 'https://katadata.co.id/podcast'},
            'off_the_script': {'name': 'Off The Script', 'url': 'https://katadata.co.id/podcast/off-the-script'},
            'flash_week': {'name': 'Flash Week', 'url': 'https://katadata.co.id/podcast/flash-week'},
            'dapur_katadata': {'name': 'Dapur Katadata', 'url': 'https://katadata.co.id/podcast/dapur-katadata'},
            'info': {'name': 'Info', 'url': 'https://katadata.co.id/info'}
        }
    },
    'otomotif': {
        'name': 'Katadata Otomotif',
        'base_url': 'https://otomotif.katadata.co.id',
        'search_url': 'https://otomotif.katadata.co.id/search?q=',
        'categories': {
            'news': {'name': 'News', 'url': 'https://otomotif.katadata.co.id/news'},
            'mobil': {'name': 'Mobil', 'url': 'https://otomotif.katadata.co.id/mobil'},
            'motor': {'name': 'Motor', 'url': 'https://otomotif.katadata.co.id/motor'},
            'ev': {'name': 'EV', 'url': 'https://otomotif.katadata.co.id/ev'},
            'review': {'name': 'Review', 'url': 'https://otomotif.katadata.co.id/review'},
            'modifikasi': {'name': 'Modifikasi', 'url': 'https://otomotif.katadata.co.id/modifikasi'},
            'komunitas': {'name': 'Komunitas', 'url': 'https://otomotif.katadata.co.id/komunitas'},
            'otosport': {'name': 'Otosport', 'url': 'https://otomotif.katadata.co.id/otosport'},
            'otopedia': {'name': 'Otopedia', 'url': 'https://otomotif.katadata.co.id/otopedia'},
            'indeks': {'name': 'Indeks', 'url': 'https://otomotif.katadata.co.id/indeks'}
        }
    }
}


def fetch_url(url, max_retries=3):
    """Fetch URL dengan retry mechanism"""
    for attempt in range(max_retries):
        try:
            logger.info(f"Fetching: {url}")
            response = session.get(url, timeout=30, allow_redirects=True)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.warning(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    return None


def generate_news_id(url):
    """Generate unique ID untuk berita"""
    # Extract angka dari URL jika ada
    match = re.search(r'-(\d+)$', url)
    if match:
        return match.group(1)
    
    # Extract dari path
    parsed = urlparse(url)
    path = parsed.path.rstrip('/')
    slug = path.split('/')[-1]
    
    # Jika ada angka di slug
    match = re.search(r'(\d+)', slug)
    if match:
        return match.group(1)
    
    # Gunakan hash dari URL
    return hashlib.md5(url.encode()).hexdigest()[:12]


def extract_date(text):
    """Extract dan format tanggal"""
    if not text:
        return ''
    
    text = text.strip()
    
    # Coba parse ISO format
    try:
        if 'T' in text:
            dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        pass
    
    # Cari pola tanggal Indonesia
    months_id = {
        'januari': '01', 'februari': '02', 'maret': '03', 'april': '04',
        'mei': '05', 'juni': '06', 'juli': '07', 'agustus': '08',
        'september': '09', 'oktober': '10', 'november': '11', 'desember': '12'
    }
    
    # Pattern: 20 Mei 2026
    pattern = r'(\d{1,2})\s+(januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)\s+(\d{4})'
    match = re.search(pattern, text.lower())
    if match:
        day = match.group(1).zfill(2)
        month = months_id.get(match.group(2), '01')
        year = match.group(3)
        
        # Cari waktu
        time_match = re.search(r'(\d{1,2}):(\d{2})', text)
        if time_match:
            return f"{year}-{month}-{day} {time_match.group(1)}:{time_match.group(2)}"
        return f"{year}-{month}-{day}"
    
    # Pattern: 2024-01-15
    pattern = r'(\d{4})-(\d{2})-(\d{2})'
    match = re.search(pattern, text)
    if match:
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    
    return text


def scrape_search_results(html, base_url, query):
    """Scrape hasil pencarian dari halaman search"""
    results = []
    
    if not html:
        logger.error("No HTML content for search results")
        return results
    
    soup = BeautifulSoup(html, 'html.parser')
    logger.info(f"Scraping search results for query: {query}")
    logger.info(f"Page title: {soup.title.string if soup.title else 'No title'}")
    
    # Strategy 1: Cari elemen dengan class search/result
    search_selectors = [
        '.search-result',
        '.search-item',
        '.result-item',
        '.article-item',
        '.post-item',
        '.news-item',
        'article.search',
        'div[class*="search"]',
        'div[class*="result"]',
        'li[class*="search"]',
        'li[class*="result"]'
    ]
    
    found_items = []
    for selector in search_selectors:
        items = soup.select(selector)
        if items and len(items) > 0:
            found_items = items
            logger.info(f"Found {len(items)} items with selector: {selector}")
            break
    
    # Strategy 2: Cari article tags
    if not found_items:
        found_items = soup.find_all('article')
        if found_items:
            logger.info(f"Found {len(found_items)} articles")
    
    # Strategy 3: Cari div dengan class article/post/item
    if not found_items:
        for class_pattern in ['article', 'post', 'item', 'news', 'listing', 'card']:
            items = soup.find_all('div', class_=re.compile(class_pattern, re.I))
            if len(items) > 2:
                found_items = items
                logger.info(f"Found {len(items)} items with class '{class_pattern}'")
                break
    
    # Jika ada items, parse
    if found_items:
        for item in found_items[:50]:
            try:
                # Cari link
                link = item.find('a', href=True)
                if not link:
                    continue
                
                href = link.get('href', '')
                full_url = urljoin(base_url, href)
                
                # Filter URL yang valid
                if not full_url.startswith(base_url):
                    continue
                
                # Cari judul
                title_elem = item.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = link.get_text(strip=True)
                
                if not title or len(title) < 10:
                    continue
                
                # Generate ID
                news_id = generate_news_id(full_url)
                
                # Cari gambar
                img = item.find('img')
                image_url = ''
                if img:
                    image_url = img.get('src') or img.get('data-src') or img.get('data-lazy-src', '')
                    if image_url and not image_url.startswith('http'):
                        image_url = urljoin(base_url, image_url)
                
                # Cari tanggal
                date_elem = item.find(['time', 'span', 'div', 'small'], 
                                     class_=re.compile(r'date|time|tanggal|publish', re.I))
                date_text = ''
                if date_elem:
                    if date_elem.name == 'time' and date_elem.get('datetime'):
                        date_text = date_elem['datetime']
                    else:
                        date_text = date_elem.get_text(strip=True)
                
                # Cari deskripsi
                desc_elem = item.find(['p', 'div', 'span'], 
                                     class_=re.compile(r'desc|excerpt|synopsis|summary|content|text', re.I))
                description = desc_elem.get_text(strip=True)[:300] if desc_elem else ''
                
                # Tentukan kategori
                category = ''
                cat_elem = item.find(['a', 'span', 'div'], class_=re.compile(r'category|kategori|section', re.I))
                if cat_elem:
                    category = cat_elem.get_text(strip=True)
                
                # Cek duplikat
                if not any(r['id'] == news_id for r in results):
                    results.append({
                        'id': news_id,
                        'title': title,
                        'date': extract_date(date_text),
                        'image': image_url,
                        'description': description,
                        'category': category,
                        'url': full_url
                    })
                    
            except Exception as e:
                logger.error(f"Error parsing search item: {str(e)}")
                continue
    
    # Strategy 4: Fallback - cari semua link yang mengandung query
    if not results:
        logger.info("Using fallback: scanning all links...")
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link.get('href', '')
            full_url = urljoin(base_url, href)
            
            if not full_url.startswith(base_url):
                continue
            
            title = link.get_text(strip=True)
            
            # Filter: judul harus mengandung kata kunci atau cukup panjang
            if len(title) < 20:
                continue
            
            # Cek apakah judul mengandung query (case insensitive)
            if query.lower() not in title.lower():
                # Cek elemen sekitar
                parent = link.parent
                parent_text = parent.get_text(strip=True) if parent else ''
                if query.lower() not in parent_text.lower():
                    continue
            
            news_id = generate_news_id(full_url)
            
            # Cari gambar
            img = link.find('img') or (link.parent.find('img') if link.parent else None)
            image_url = ''
            if img:
                image_url = img.get('src') or img.get('data-src', '')
                if image_url and not image_url.startswith('http'):
                    image_url = urljoin(base_url, image_url)
            
            if not any(r['id'] == news_id for r in results):
                results.append({
                    'id': news_id,
                    'title': title,
                    'date': '',
                    'image': image_url,
                    'description': '',
                    'category': '',
                    'url': full_url
                })
    
    logger.info(f"Total search results: {len(results)}")
    return results


def scrape_google_search(query, domain_filter):
    """Scrape menggunakan Google Custom Search sebagai fallback"""
    results = []
    
    try:
        # Gunakan Google search
        site_filter = "katadata.co.id" if domain_filter == 'utama' else "otomotif.katadata.co.id"
        search_query = f"{query} site:{site_filter}"
        google_url = f"https://www.google.com/search?q={quote(search_query)}&num=20"
        
        logger.info(f"Trying Google search: {google_url}")
        
        session_copy = create_session()
        session_copy.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        
        response = session_copy.get(google_url, timeout=15)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Cari hasil pencarian Google
            search_results = soup.find_all('div', class_='g')
            
            for result in search_results[:20]:
                try:
                    # Cari link
                    link_elem = result.find('a', href=True)
                    if not link_elem:
                        continue
                    
                    href = link_elem['href']
                    
                    # Filter link yang mengarah ke katadata
                    if 'katadata.co.id' not in href:
                        continue
                    
                    # Bersihkan URL Google redirect
                    if '/url?q=' in href:
                        from urllib.parse import parse_qs
                        parsed = urlparse(href)
                        params = parse_qs(parsed.query)
                        if 'q' in params:
                            href = params['q'][0]
                    
                    # Cari judul
                    title_elem = result.find('h3')
                    title = title_elem.get_text(strip=True) if title_elem else link_elem.get_text(strip=True)
                    
                    if not title or len(title) < 10:
                        continue
                    
                    # Cari deskripsi
                    desc_elem = result.find('div', class_=re.compile(r'VwiC3b|st'))
                    description = desc_elem.get_text(strip=True)[:300] if desc_elem else ''
                    
                    news_id = generate_news_id(href)
                    
                    results.append({
                        'id': news_id,
                        'title': title,
                        'date': '',
                        'image': '',
                        'description': description,
                        'category': '',
                        'url': href
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing Google result: {str(e)}")
                    continue
            
            logger.info(f"Found {len(results)} results from Google")
            
    except Exception as e:
        logger.error(f"Google search failed: {str(e)}")
    
    return results


def scrape_category_listing(html, base_url, category_name):
    """Scrape halaman kategori untuk mendapatkan list berita"""
    news_list = []
    
    if not html:
        logger.error(f"No HTML content for category: {category_name}")
        return news_list
    
    soup = BeautifulSoup(html, 'html.parser')
    logger.info(f"Parsing category: {category_name}")
    
    # Cari semua tag article
    articles = soup.find_all('article')
    if articles:
        logger.info(f"Found {len(articles)} articles with <article> tag")
        
        for article in articles[:30]:
            try:
                link = article.find('a', href=True)
                if not link:
                    continue
                
                href = link.get('href', '')
                full_url = urljoin(base_url, href)
                
                if not full_url.startswith(base_url):
                    continue
                
                title_elem = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = link.get_text(strip=True)
                
                if not title or len(title) < 15:
                    continue
                
                news_id = generate_news_id(full_url)
                
                img = article.find('img')
                image_url = ''
                if img:
                    image_url = img.get('src') or img.get('data-src') or img.get('data-lazy-src', '')
                    if image_url and not image_url.startswith('http'):
                        image_url = urljoin(base_url, image_url)
                
                date_elem = article.find(['time', 'span', 'div'], class_=re.compile(r'date|time|tanggal|publish', re.I))
                date_text = ''
                if date_elem:
                    if date_elem.name == 'time' and date_elem.get('datetime'):
                        date_text = date_elem['datetime']
                    else:
                        date_text = date_elem.get_text(strip=True)
                
                desc_elem = article.find(['p', 'div'], class_=re.compile(r'desc|excerpt|synopsis|summary', re.I))
                description = desc_elem.get_text(strip=True)[:300] if desc_elem else ''
                
                news_data = {
                    'id': news_id,
                    'title': title,
                    'date': extract_date(date_text),
                    'image': image_url,
                    'description': description,
                    'category': category_name,
                    'url': full_url
                }
                
                news_list.append(news_data)
                
            except Exception as e:
                logger.error(f"Error parsing article: {str(e)}")
                continue
    
    # Fallback: cari div dengan class
    if not news_list:
        logger.info("No articles found, trying alternative methods...")
        
        for class_pattern in ['article', 'post', 'item', 'news', 'listing', 'card', 'grid']:
            items = soup.find_all('div', class_=re.compile(class_pattern, re.I))
            if len(items) > 3:
                logger.info(f"Found {len(items)} items with class '{class_pattern}'")
                
                for item in items[:30]:
                    try:
                        link = item.find('a', href=True)
                        if not link:
                            continue
                        
                        href = link.get('href', '')
                        full_url = urljoin(base_url, href)
                        
                        if not full_url.startswith(base_url):
                            continue
                        
                        title_elem = item.find(['h2', 'h3', 'h4', 'h5'])
                        title = title_elem.get_text(strip=True) if title_elem else link.get_text(strip=True)
                        
                        if not title or len(title) < 15:
                            continue
                        
                        news_id = generate_news_id(full_url)
                        
                        img = item.find('img')
                        image_url = ''
                        if img:
                            image_url = img.get('src') or img.get('data-src', '')
                            if image_url and not image_url.startswith('http'):
                                image_url = urljoin(base_url, image_url)
                        
                        date_elem = item.find(['time', 'span'], class_=re.compile(r'date|time', re.I))
                        date_text = date_elem.get_text(strip=True) if date_elem else ''
                        
                        news_data = {
                            'id': news_id,
                            'title': title,
                            'date': extract_date(date_text),
                            'image': image_url,
                            'description': '',
                            'category': category_name,
                            'url': full_url
                        }
                        
                        if not any(n['id'] == news_id for n in news_list):
                            news_list.append(news_data)
                            
                    except Exception as e:
                        logger.error(f"Error parsing item: {str(e)}")
                        continue
                
                if news_list:
                    break
    
    # Fallback terakhir: scan semua link
    if not news_list:
        logger.info("Using final fallback: scanning all links...")
        all_links = soup.find_all('a', href=True)
        
        for link in all_links:
            href = link.get('href', '')
            full_url = urljoin(base_url, href)
            
            if not full_url.startswith(base_url):
                continue
            
            title = link.get_text(strip=True)
            if len(title) < 30:
                continue
            
            news_id = generate_news_id(full_url)
            
            img = link.find('img')
            if not img and link.parent:
                img = link.parent.find('img')
            image_url = ''
            if img:
                image_url = img.get('src') or img.get('data-src', '')
                if image_url and not image_url.startswith('http'):
                    image_url = urljoin(base_url, image_url)
            
            news_data = {
                'id': news_id,
                'title': title,
                'date': '',
                'image': image_url,
                'description': '',
                'category': category_name,
                'url': full_url
            }
            
            if not any(n['id'] == news_id for n in news_list):
                news_list.append(news_data)
    
    logger.info(f"Total news found for {category_name}: {len(news_list)}")
    return news_list


def scrape_full_article(url):
    """Scrape artikel lengkap dengan full content"""
    logger.info(f"Scraping full article: {url}")
    
    html = fetch_url(url)
    if not html:
        logger.error(f"Failed to fetch article: {url}")
        return None
    
    soup = BeautifulSoup(html, 'html.parser')
    
    article_data = {
        'id': generate_news_id(url),
        'title': '',
        'date': '',
        'author': '',
        'category': '',
        'content': '',
        'description': '',
        'images': [],
        'tags': []
    }
    
    try:
        # 1. EXTRACT TITLE
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            article_data['title'] = og_title['content']
        
        if not article_data['title']:
            twitter_title = soup.find('meta', attrs={'name': 'twitter:title'})
            if twitter_title and twitter_title.get('content'):
                article_data['title'] = twitter_title['content']
        
        if not article_data['title']:
            h1 = soup.find('h1')
            if h1:
                article_data['title'] = h1.get_text(strip=True)
        
        # 2. EXTRACT DATE
        for meta_name in ['article:published_time', 'date', 'pubdate', 'dc.date', 'dcterms.created']:
            meta_tag = soup.find('meta', property=meta_name) or soup.find('meta', attrs={'name': meta_name})
            if meta_tag and meta_tag.get('content'):
                article_data['date'] = extract_date(meta_tag['content'])
                break
        
        if not article_data['date']:
            time_tag = soup.find('time', datetime=True)
            if time_tag:
                article_data['date'] = extract_date(time_tag['datetime'])
        
        if not article_data['date']:
            date_elem = soup.find(['span', 'div', 'p'], class_=re.compile(r'date|time|tanggal|publish', re.I))
            if date_elem:
                article_data['date'] = extract_date(date_elem.get_text(strip=True))
        
        # 3. EXTRACT AUTHOR
        for meta_name in ['author', 'article:author', 'dc.creator']:
            meta_tag = soup.find('meta', property=meta_name) or soup.find('meta', attrs={'name': meta_name})
            if meta_tag and meta_tag.get('content'):
                article_data['author'] = meta_tag['content']
                break
        
        if not article_data['author']:
            author_elem = soup.find(['a', 'span', 'div'], class_=re.compile(r'author|penulis|writer|byline', re.I))
            if author_elem:
                author_text = author_elem.get_text(strip=True)
                author_text = re.sub(r'(?i)(oleh|by|penulis|author|writer|reporter)\s*[:]?\s*', '', author_text)
                article_data['author'] = author_text.strip()
        
        # 4. EXTRACT CATEGORY
        cat_meta = soup.find('meta', property='article:section')
        if cat_meta and cat_meta.get('content'):
            article_data['category'] = cat_meta['content']
        
        if not article_data['category']:
            cat_elem = soup.find(['a', 'span'], class_=re.compile(r'category|kategori', re.I))
            if cat_elem:
                article_data['category'] = cat_elem.get_text(strip=True)
        
        # 5. EXTRACT DESCRIPTION
        og_desc = soup.find('meta', property='og:description')
        if og_desc and og_desc.get('content'):
            article_data['description'] = og_desc['content']
        
        if not article_data['description']:
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                article_data['description'] = meta_desc['content']
        
        # 6. EXTRACT FULL CONTENT
        content_parts = []
        
        content_container = None
        content_selectors = [
            'article',
            '.article-content',
            '.post-content',
            '.entry-content',
            '.detail-content',
            '.content-body',
            '.article-body',
            '#article-content',
            '.single-content',
            '.read-content',
            '.main-content',
            'main'
        ]
        
        for selector in content_selectors:
            content_container = soup.select_one(selector)
            if content_container:
                logger.info(f"Found content container: {selector}")
                break
        
        if content_container:
            unwanted = content_container.find_all(['script', 'style', 'nav', 'iframe', 
                                                   'aside', '.advertisement', '.ads', 
                                                   '.social-share', '.related-posts',
                                                   '.comments', '.newsletter'])
            for elem in unwanted:
                elem.decompose()
            
            text_elements = content_container.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 
                                                        'blockquote', 'li', 'div.text', 'span.text'])
            
            for elem in text_elements:
                text = elem.get_text(strip=True)
                if text and len(text) > 20:
                    if elem.name.startswith('h'):
                        content_parts.append(f"{text}")
                    elif elem.name == 'blockquote':
                        content_parts.append(f"> {text}")
                    else:
                        content_parts.append(text)
        
        if not content_parts:
            body = soup.find('body')
            if body:
                for unwanted in body.find_all(['script', 'style', 'nav', 'header', 'footer']):
                    unwanted.decompose()
                
                paragraphs = body.find_all('p')
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if text and len(text) > 30:
                        content_parts.append(text)
        
        article_data['content'] = ''.join(content_parts)
        
        # 7. EXTRACT IMAGES
        img_container = content_container or soup
        images = img_container.find_all('img')
        
        image_list = []
        seen_urls = set()
        
        for img in images[:20]:
            img_url = (img.get('src') or img.get('data-src') or 
                      img.get('data-lazy-src') or img.get('data-original') or '')
            
            if img_url:
                skip_patterns = ['avatar', 'icon', 'logo', 'pixel', 'blank', 'placeholder', 
                               '1x1', 'spacer', 'emoji', 'rating', 'star']
                
                if not any(skip in img_url.lower() for skip in skip_patterns):
                    if not img_url.startswith('http'):
                        img_url = urljoin(url, img_url)
                    
                    if img_url not in seen_urls:
                        seen_urls.add(img_url)
                        
                        caption = img.get('alt', '') or img.get('title', '')
                        
                        figure = img.find_parent('figure')
                        if figure:
                            figcaption = figure.find('figcaption')
                            if figcaption:
                                caption = figcaption.get_text(strip=True)
                        
                        image_list.append({
                            'url': img_url,
                            'caption': caption
                        })
        
        article_data['images'] = image_list
        
        # 8. EXTRACT TAGS
        tags = set()
        tag_selectors = ['.tags a', '.tag-list a', '.post-tags a', 'a[rel="tag"]']
        
        for selector in tag_selectors:
            for tag in soup.select(selector):
                tag_text = tag.get_text(strip=True)
                if tag_text:
                    tags.add(tag_text)
        
        article_data['tags'] = list(tags)
        
        logger.info(f"Successfully scraped: {article_data['title'][:50]}...")
        logger.info(f"Content length: {len(article_data['content'])} chars")
        logger.info(f"Images found: {len(image_list)}")
        
        return article_data
        
    except Exception as e:
        logger.error(f"Error scraping article: {str(e)}")
        return article_data


# ============ API ENDPOINTS ============

@app.route('/')
def home():
    return jsonify({
        'status': 'success',
        'api': 'Katadata News Crawler API',
        'version': '5.0.0',
        'description': 'REST API untuk scraping berita dari Katadata.co.id - NO WEBVIEW',
        'domains': {
            'utama': '/utama',
            'otomotif': '/otomotif'
        },
        'endpoints': {
            'domain_info': '/{domain}',
            'list_categories': '/{domain}/categories',
            'category_news': '/{domain}/categories/{category_id}',
            'news_detail': '/{domain}/categories/{category_id}/news/{news_id}',
            'search': '/{domain}/search?q={query}'
        },
        'examples': {
            'list_categories': '/utama/categories',
            'list_nasional_news': '/utama/categories/nasional',
            'news_detail': '/utama/categories/nasional/news/12345',
            'search_utama': '/utama/search?q=ekonomi',
            'search_otomotif': '/otomotif/search?q=mobil%20listrik'
        }
    })


@app.route('/<domain>')
def domain_info(domain):
    if domain not in CONFIG:
        return jsonify({
            'status': 'error',
            'message': f'Domain "{domain}" tidak ditemukan',
            'available': list(CONFIG.keys())
        }), 404
    
    config = CONFIG[domain]
    return jsonify({
        'status': 'success',
        'domain': domain,
        'name': config['name'],
        'base_url': config['base_url'],
        'search_url': config['search_url'],
        'total_categories': len(config['categories'])
    })


@app.route('/<domain>/categories')
def list_all_categories(domain):
    if domain not in CONFIG:
        return jsonify({
            'status': 'error',
            'message': f'Domain "{domain}" tidak ditemukan'
        }), 404
    
    config = CONFIG[domain]
    categories = []
    
    for cat_id, cat_info in config['categories'].items():
        categories.append({
            'id': cat_id,
            'name': cat_info['name'],
            'endpoint': f'/{domain}/categories/{cat_id}'
        })
    
    return jsonify({
        'status': 'success',
        'domain': domain,
        'total_categories': len(categories),
        'categories': categories
    })


@app.route('/<domain>/categories/<category_id>')
def category_news(domain, category_id):
    if domain not in CONFIG:
        return jsonify({
            'status': 'error',
            'message': f'Domain "{domain}" tidak ditemukan'
        }), 404
    
    config = CONFIG[domain]
    
    if category_id not in config['categories']:
        return jsonify({
            'status': 'error',
            'message': f'Kategori "{category_id}" tidak ditemukan',
            'available_categories': list(config['categories'].keys())
        }), 404
    
    cat_info = config['categories'][category_id]
    
    # Cek cache
    cache_key = f"list_{domain}_{category_id}"
    cached_news = cache.get(cache_key)
    
    if cached_news:
        news_without_url = []
        for item in cached_news:
            news_item = {k: v for k, v in item.items() if k != 'url'}
            news_item['detail_endpoint'] = f'/{domain}/categories/{category_id}/news/{item["id"]}'
            news_without_url.append(news_item)
        
        return jsonify({
            'status': 'success',
            'domain': domain,
            'category': {
                'id': category_id,
                'name': cat_info['name']
            },
            'total_news': len(news_without_url),
            'news': news_without_url,
            'cached': True
        })
    
    # Fetch dan scrape
    logger.info(f"Fetching category: {category_id} from {cat_info['url']}")
    html = fetch_url(cat_info['url'])
    
    if not html:
        return jsonify({
            'status': 'error',
            'message': 'Gagal mengambil data dari server'
        }), 500
    
    news_list = scrape_category_listing(html, config['base_url'], category_id)
    
    # Cache data
    cache.set(cache_key, news_list)
    
    # Simpan mapping ID ke URL
    for news in news_list:
        mapping_key = f"url_{domain}_{news['id']}"
        cache.set(mapping_key, news['url'])
    
    # Hapus URL dari response
    news_without_url = []
    for item in news_list:
        news_item = {k: v for k, v in item.items() if k != 'url'}
        news_item['detail_endpoint'] = f'/{domain}/categories/{category_id}/news/{item["id"]}'
        news_without_url.append(news_item)
    
    return jsonify({
        'status': 'success',
        'domain': domain,
        'category': {
            'id': category_id,
            'name': cat_info['name']
        },
        'total_news': len(news_without_url),
        'news': news_without_url
    })


@app.route('/<domain>/categories/<category_id>/news/<news_id>')
def news_detail(domain, category_id, news_id):
    if domain not in CONFIG:
        return jsonify({
            'status': 'error',
            'message': f'Domain "{domain}" tidak ditemukan'
        }), 404
    
    if category_id not in CONFIG[domain]['categories']:
        return jsonify({
            'status': 'error',
            'message': f'Kategori "{category_id}" tidak ditemukan'
        }), 404
    
    # Cek cache detail
    detail_cache_key = f"detail_{domain}_{news_id}"
    cached_detail = cache.get(detail_cache_key)
    
    if cached_detail:
        detail_response = {k: v for k, v in cached_detail.items() if k != 'url'}
        return jsonify({
            'status': 'success',
            'domain': domain,
            'category': category_id,
            'news': detail_response,
            'cached': True
        })
    
    # Dapatkan URL asli
    url_cache_key = f"url_{domain}_{news_id}"
    article_url = cache.get(url_cache_key)
    
    if not article_url:
        list_cache_key = f"list_{domain}_{category_id}"
        cached_list = cache.get(list_cache_key)
        
        if cached_list:
            for news in cached_list:
                if news['id'] == news_id:
                    article_url = news['url']
                    break
    
    if not article_url:
        return jsonify({
            'status': 'error',
            'message': 'Artikel tidak ditemukan. Silakan akses ulang kategori untuk memperbarui cache.'
        }), 404
    
    # Fetch artikel
    logger.info(f"Fetching article detail: {article_url}")
    article_detail = scrape_full_article(article_url)
    
    if not article_detail:
        return jsonify({
            'status': 'error',
            'message': 'Gagal mengambil detail artikel'
        }), 500
    
    # Cache detail
    cache.set(detail_cache_key, article_detail)
    
    detail_response = {k: v for k, v in article_detail.items() if k != 'url'}
    
    return jsonify({
        'status': 'success',
        'domain': domain,
        'category': category_id,
        'news': detail_response
    })


@app.route('/<domain>/search')
def search_news(domain):
    """Endpoint search untuk domain tertentu"""
    if domain not in CONFIG:
        return jsonify({
            'status': 'error',
            'message': f'Domain "{domain}" tidak ditemukan',
            'available': list(CONFIG.keys())
        }), 404
    
    query = request.args.get('q', '')
    
    if not query:
        return jsonify({
            'status': 'error',
            'message': 'Parameter "q" diperlukan untuk pencarian',
            'example': f'/{domain}/search?q=kata+kunci'
        }), 400
    
    if len(query) < 3:
        return jsonify({
            'status': 'error',
            'message': 'Query pencarian minimal 3 karakter'
        }), 400
    
    config = CONFIG[domain]
    
    # Cek cache
    cache_key = f"search_{domain}_{query}"
    cached_results = cache.get(cache_key)
    
    if cached_results:
        # Hapus URL dari response
        results_without_url = []
        for item in cached_results:
            news_item = {k: v for k, v in item.items() if k != 'url'}
            if news_item.get('id'):
                news_item['detail_endpoint'] = f'/{domain}/categories/{news_item.get("category", "uncategorized")}/news/{news_item["id"]}'
            results_without_url.append(news_item)
        
        return jsonify({
            'status': 'success',
            'domain': domain,
            'query': query,
            'total_results': len(results_without_url),
            'results': results_without_url,
            'cached': True
        })
    
    logger.info(f"Searching in {domain} for: {query}")
    
    # Strategy 1: Gunakan search URL internal
    search_url = f"{config['search_url']}{quote(query)}"
    html = fetch_url(search_url)
    
    results = []
    
    if html:
        results = scrape_search_results(html, config['base_url'], query)
    
    # Strategy 2: Jika hasil kosong, coba Google search
    if not results:
        logger.info("No results from internal search, trying Google...")
        results = scrape_google_search(query, domain)
    
    # Strategy 3: Jika masih kosong, coba search di halaman utama
    if not results:
        logger.info("Trying to scrape from main page...")
        main_html = fetch_url(config['base_url'])
        if main_html:
            soup = BeautifulSoup(main_html, 'html.parser')
            all_links = soup.find_all('a', href=True)
            
            for link in all_links:
                href = link.get('href', '')
                full_url = urljoin(config['base_url'], href)
                
                if not full_url.startswith(config['base_url']):
                    continue
                
                title = link.get_text(strip=True)
                
                # Cek apakah query ada dalam judul
                if query.lower() in title.lower() and len(title) > 20:
                    news_id = generate_news_id(full_url)
                    
                    results.append({
                        'id': news_id,
                        'title': title,
                        'date': '',
                        'image': '',
                        'description': '',
                        'category': '',
                        'url': full_url
                    })
    
    # Cache hasil
    cache.set(cache_key, results)
    
    # Simpan URL mapping
    for result in results:
        mapping_key = f"url_{domain}_{result['id']}"
        cache.set(mapping_key, result['url'])
    
    # Hapus URL dari response
    results_without_url = []
    for item in results:
        news_item = {k: v for k, v in item.items() if k != 'url'}
        if news_item.get('id'):
            news_item['detail_endpoint'] = f'/{domain}/categories/{news_item.get("category", "uncategorized")}/news/{news_item["id"]}'
        results_without_url.append(news_item)
    
    return jsonify({
        'status': 'success',
        'domain': domain,
        'query': query,
        'total_results': len(results_without_url),
        'results': results_without_url
    })


@app.route('/clear-cache')
def clear_cache():
    cache.clear()
    return jsonify({
        'status': 'success',
        'message': 'Cache berhasil dibersihkan'
    })


@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    print("=" * 70)
    print("  Katadata News Crawler API v5.0")
    print("  Complete with Search Functionality")
    print("=" * 70)
    print(f"  Server running at: http://0.0.0.0:5000")
    print(f"  Documentation: http://localhost:5000/")
    print("  ✨ SEARCH ENDPOINTS:")
    print("  • /utama/search?q=ekonomi")
    print("  • /otomotif/search?q=mobil%20listrik")
    print("  📋 CATEGORY ENDPOINTS:")
    print("  • /utama/categories")
    print("  • /utama/categories/nasional")
    print("  • /utama/categories/nasional/news/12345")
    print("  🚀 Features:")
    print("  • Full text content extraction")
    print("  • Multi-strategy search (internal + Google fallback)")
    print("  • Thread-safe caching (10 minutes)")
    print("  • NO webview URLs in response")
    print("=" * 70)
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)