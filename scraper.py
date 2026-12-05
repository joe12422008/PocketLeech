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


S = requests.Session()
URL = "https://pokemmo.shoutwiki.com/w/api.php"

PARAMS = {
    "action": "query",
    "format": "json",
    "list": "allpages",
    "apfrom": "EV Training",
}

R = S.get(url=URL, params=PARAMS)
DATA = R.json()

PAGES = DATA["query"]["allpages"]

for page in PAGES:
    print(page["title"])