import json

def write_json_report (page_data: dict, filename='report.json'):
    sorted_list = sorted(page_data.values(), key=lambda p: p['url'])
    f = open(filename, 'w', encoding="utf-8")
    json.dump(sorted_list, f, indent=2)