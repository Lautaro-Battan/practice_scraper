import sys, asyncio
from crawl import crawl_site_async
from json_report import write_json_report

if len(sys.argv) != 4:
    print("usage: main.py URL max_concurrency max_pages")
    sys.exit(1)
else:
    print(f'starting crawl of: {sys.argv[1]}')

async def main():
    page_data = await crawl_site_async(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    print (f'Total pages crawled: {len(page_data)}')
    write_json_report(page_data)
if __name__ == "__main__":
    asyncio.run(main())
