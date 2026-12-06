import requests
from bs4 import BeautifulSoup
import time 

S = requests.Session()
URL = "https://pokemmo.shoutwiki.com/w/api.php"
PARAMS = {
    "action": "query",
    "aplimit": "5",
    "list": "allpages",
    "format": "json",
}

R = S.get(url=URL, params=PARAMS)
DATA = R.json()
PAGES = DATA["query"]["allpages"]


for p in PAGES:
    title = p["title"]


    PARAMS = {
        "action": "parse",
        "page": title,
        "format": "json",
        "prop" : "text"

        }

    page_request = S.get(url=URL, params=PARAMS)
    page_data = page_request.json()
    
    if "parse" not in page_data or "text" not in page_data["parse"]:
        print(f"No data in {title}, skipping")
        continue

    raw_html = page_data["parse"]["text"]["*"]
    soup = BeautifulSoup(raw_html, "html.parser")

    edit_sections = soup.find_all(class_="mw-editsection")
    for tag in edit_sections:
        tag.decompose()

    toc = soup.find(id="toc") # finding the table of contents to remove 
    if toc != None:
        toc.decompose()

    links = soup.find_all('a')  #finding links to convert to markdown style links 
    for link in links: 
        link_text = link.get_text().strip()
        if link_text:
            link.replace_with(f"[[{link_text}]]")
        else:
            link.decompose()

    clean_content = soup.get_text()


    safe_title = title.replace("/", "_").replace(":", "_")
    filepath = f"wiki_data/{safe_title}.md"

    with open(filepath, "w", encoding="utf-8") as file:
        file.write(clean_content)
    print(f"saved in {filepath}")
    time.sleep(1)





    



