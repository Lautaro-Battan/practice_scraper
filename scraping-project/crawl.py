from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict
import requests, asyncio, aiohttp

class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

class AsyncCrawler:
    def __init__(self, base_url: str, max_concurrency, max_pages):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data: dict = {}
        self.visited: set = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.max_pages:int = max_pages
        self.should_stop: bool = False
        self.all_tasks: set = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self


    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        if self.should_stop == True:
            return False
        async with self.lock:
            if normalized_url in self.visited:
                return False
            if len(self.visited) == self.max_pages:
                self.should_stop = True
                print('Reached maximum number of pages to crawl.')
                return False

            self.visited.add(normalized_url)
            return True

    async def get_html(self, url):
        try:
            async with self.session.get(url) as response:
                if response.status > 399:
                    raise Exception(f'got HTTP error: {response.status} {response.reason}')
                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type:
                    raise Exception(f"got non-HTML response: {content_type}")
                return await response.text()
        except Exception as e:
            print(e)
            return None

    async def crawl_page(self, current_url):
        if self.should_stop is True:
            return
        current_url_split = urlsplit(current_url)
        current_url_norm = normalize_url(current_url)
        if self.base_domain != current_url_split.netloc:
            return
        is_new = await self.add_page_visit(current_url_norm)
        if not is_new:
            return
        async with self.semaphore:
            html = await self.get_html(current_url)
            if html is None:
                return
            page_info = extract_page_data(html, current_url)
            print(f'{current_url}')
            async with self.lock:
                self.page_data[current_url_norm] = page_info
        tasks = []
        for url in page_info['outgoing_links']:
            task = asyncio.create_task(self.crawl_page(url))
            self.all_tasks.add(task)
            tasks.append(task)
            task.add_done_callback(self.all_tasks.discard)
        await asyncio.gather(*tasks)
        

                
        
    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data

async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        result = await crawler.crawl()
        return result




def normalize_url(url: str):
    parsed_url = urlsplit(url)
    return parsed_url.netloc + parsed_url.path

def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    if soup.h1 == None:
        return soup.h2.get_text()
    return soup.h1.get_text()

def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    main_section = soup.find("main")
    if isinstance(main_section, Tag):
        first_p = main_section.find("p")
    else:
        first_p = soup.find("p")

    return first_p.get_text(strip=True) if isinstance(first_p, Tag) else ""

def get_urls_from_html(html: str, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    list = []
    for i in soup.find_all('a'):
       list.append(urljoin(base_url, i.get('href')))
    return list

def get_images_from_html(html: str, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    list = []
    for i in soup.find_all('img'):
         list.append(urljoin(base_url, i.get('src')))
    return list

def extract_page_data(html: str, page_url: str):
    data_dict = PageData()
    data_dict['url'] = page_url 
    data_dict['heading'] = get_heading_from_html(html) 
    data_dict['first_paragraph'] = get_first_paragraph_from_html(html)
    data_dict['outgoing_links'] = get_urls_from_html(html, page_url)
    data_dict['image_urls'] = get_images_from_html(html, page_url)
    return (data_dict)

def get_html(url: str) -> str:
    try:
        response = requests.get(url, headers={"User-Agent": "BootCrawler/1.0"})
    except Exception as e:
        raise Exception(f"network error while fetching {url}: {e}")

    if response.status_code > 399:
        raise Exception(f"got HTTP error: {response.status_code} {response.reason}")

    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type:
        raise Exception(f"got non-HTML response: {content_type}")

    return response.text

def crawl_page(base_url, current_url=None, page_data=None):
    if current_url == None:
        current_url = base_url
    if page_data == None:
        page_data = {}
    base_url_split= urlsplit(base_url)
    current_url_split = urlsplit(current_url)
    current_url_norm = normalize_url(current_url)
    if base_url_split.netloc != current_url_split.netloc:
        return page_data
    if f'{current_url_norm}' in page_data:
        return page_data
    try:
        html = get_html(current_url) 
    except Exception as e:
        print (e)
        return page_data
    
    page_data[current_url_norm] = extract_page_data(html, current_url)
    
    for i in page_data[current_url_norm]['outgoing_links']:
        page_data = crawl_page(base_url, i, page_data)
    return page_data



