#test 
import requests
from urllib.request import urlopen
from bs4 import BeautifulSoup
#page = urlopen("https://pokemmo.shoutwiki.com/wiki/Breeding")
#oup = BeautifulSoup(page, "html.parser")

#with open("test.txt", "w") as file:
    #file.write(soup.getText())
#
#payload = {"page": 2, "count": 25}
#r = requests.get("https://pokemmo.shoutwiki.com/wiki/EV_Training", params=payload)
#print(r.urlc)

'''
S = requests.Session()
URL = "https://pokemmo.shoutwiki.com/w/api.php"

PARAMS = {
    "action": "parse",
    "format": "text",
    "list": "allpages",
    "apfrom": "EV Training",
}

R = S.get(url=URL, params=PARAMS)
DATA = R.text

PAGES = DATA["parse"]["allpages"]
'''
import requests

S = requests.Session()

URL = "https://pokemmo.shoutwiki.com/w/api.php"

PARAMS = {
    "action": "parse",
    "page": "EV Training",
    "format": "json",
    "prop" : "text"

}

R = S.get(url=URL, params=PARAMS)
DATA = R.json()



print("STATUS:", R.status_code)
print("PREVIEW:", R.text[:300]) # Prints just the first 300 characters

#print(DATA["parse"]["text"])

raw_html = DATA["parse"]["text"]["*"]
soup = BeautifulSoup(raw_html, "html.parser")

edit_sections = soup.find_all(class_="mw-editsection")
for tag in edit_sections:
    tag.decompose()

quick = soup.find(id="toc")
#print(quick)

toc = soup.find(id="toc") # finding the table of contents to remove 
if toc != None:
    toc.decompose()

links = soup.find_all('<a')  #finding links to convert to markdown style links 
for link in links: 
    link_text = link.get_text()
    link.replace_with(f"[[{link_text}]]")



clean_content = soup.get_text() 

with open("EV_Training.md", "w") as file:
    file.write(clean_content)
    

    



