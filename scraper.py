#test 
from urllib.request import urlopen
from bs4 import BeautifulSoup
page = urlopen("https://pokemmo.shoutwiki.com/wiki/Breeding")
soup = BeautifulSoup(page, "html.parser")

with open("test.txt", "w") as file:
    file.write(soup.getText())
    




