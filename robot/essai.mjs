import fs from "node:fs";
const UA={"User-Agent":"Precieux/1.16 (+https://thieuthieudi.github.io/bluraytheque/)"};
const L={altered:"https://api.altered.gg/cards?page=1&itemsPerPage=2&locale=fr-fr",
alteredsets:"https://api.altered.gg/card_sets?locale=fr-fr",
swu:"https://admin.starwarsunlimited.com/api/card-list?locale=fr&pagination[page]=1&pagination[pageSize]=2",
swu2:"https://admin.starwarsunlimited.com/api/cards?locale=fr&pagination[page]=1&pagination[pageSize]=2",
riot:"https://riftbound.leagueoflegends.com/fr-fr/card-gallery/",
fftcg:"https://fftcg.square-enix-games.com/fr/get-cards",
fftcg2:"https://fftcg.square-enix-games.com/en/get-cards",
tcgcsv:"https://tcgcsv.com/tcgplayer/23/groups",
tcgprod:"https://tcgcsv.com/tcgplayer/71/22937/products",
scry:"https://api.scryfall.com/bulk-data",
ygo:"https://db.ygoprodeck.com/api/v7/cardinfo.php?language=fr&num=2&offset=0",
tcgdex:"https://api.tcgdex.net/v2/fr/sets/dp1",
fab:"https://cards.fabtcg.com/api/search/v1/cards/?language=fr",
dbfw:"https://www.dbs-cardgame.com/fw/fr/cardlist/", dbs:"https://www.dbs-cardgame.com/fr/cardlist/",
digimon:"https://fr.digimoncard.com/cards/", gundam:"https://www.gundam-gcg.com/fr/cards/", naruto:"https://www.narutotcgmythos.com/fr/cards"};
const out={};
for(const [k,u] of Object.entries(L)){try{const r=await fetch(u,{headers:{...UA,Accept:"*/*"},signal:AbortSignal.timeout(40000)});const t=await r.text();let i=0;if(k=="riot"){i=t.indexOf("__NEXT_DATA__");}
out[k]={st:r.status,url:r.url,len:t.length,t:t.slice(Math.max(0,i),Math.max(0,i)+(k=="riot"?9000:2500))};}catch(e){out[k]={err:String(e),c:String(e.cause||"")}}}
fs.mkdirSync("out",{recursive:true});fs.writeFileSync("out/essai.json",JSON.stringify(out,null,1));
