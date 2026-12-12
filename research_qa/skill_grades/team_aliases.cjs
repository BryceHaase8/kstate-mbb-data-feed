// Research-only season 2027 school aliases. Explicit mappings reviewed from source labels + DI roster labels and corroborating names; not website's full player alias map.
const aliases={
  "Virginia Military Keydets": "2678",
  "Indiana University - Indianapolis Jaguars": "85",
  "Citadel Bulldogs": "2643",
  "St. Thomas (MN) Tommies": "2900",
  "Massachusetts Lowell": "2349",
  "North Carolina State Wolfpack": "152",
  "Connecticut Huskies": "41",
  "North Carolina-Asheville Bulldogs": "2427",
  "Nebraska-Omaha Mavericks": "2437",
  "Long Beach State 49ers": "299",
  "Albany Great Danes": "399",
  "Middle Tennessee State Blue Raiders": "2393",
  "Texas-(Arlington) Mavericks": "250",
  "Texas-(San Antonio) Roadrunners": "2636",
  "Loyola (MD) Greyhounds": "2352",
  "Lindenwood University Lions": "2815",
  "Evansville Aces": "339",
  "USC Upstate Spartans": "2908",
  "Queens University of Charlotte Royals": "2511",
  "Detroit Titans": "2174",
  "Southern Methodist Mustangs": "2567",
  "Appalachian State Mountaineers": "2026",
  "Kennesaw State Fighting Owls": "338",
  "Miami (FL) Hurricanes": "2390",
  "Brigham Young Cougars": "252",
  "Wisconsin-(Green Bay) Phoenix": "2739",
  "North Carolina-Wilmington Seahawks": "350",
  "Delaware Fightin Blue Hens": "48",
  "Bryant University Bulldogs": "2803",
  "Louisiana-(Monroe) Warhawks": "2433",
  "Tennessee-Martin Skyhawks": "2630",
  "Southeastern Louisiana Lions": "2545",
  "UMKC Kangaroos": "140",
  "McNeese State Cowboys": "2377",
  "Sam Houston State Bearkats": "2534",
  "Utah Tech University Trailblazers": "3101",
  "Illinois-Chicago Flames": "82",
  "Wisconsin-(Milwaukee) Panthers": "270",
  "Mississippi Rebels": "145",
  "Hawaii Warriors": "62",
  "Virginia Commonwealth Rams": "2670",
  "Stonehill College Skyhawks": "284",
  "Louisiana-(Lafayette) Ragin Cajuns": "309",
  "Arkansas-(Little Rock) Trojans": "2031",
  "Central Connecticut State Blue Devils": "2115",
  "Seattle Redhawks": "2547",
  "Cal Poly SLO Mustangs": "13",
  "Texas-(Austin) Longhorns": "251",
  "Valparaiso University": "2674",
  "Long Island Sharks": "112358",
  "Grand Canyon University Antelopes": "2253",
  "Texas-(Rio Grande Valley) Vaqueros": "292",
  "Nicholls State Colonels": "2447",
  "Grambling State Tigers": "2755",
  "Southern University Jaguars": "2582"
};
function aliasIndex(roster,season,base,aliases,norm){
 const idx=base(roster,season), teams=new Map();
 const add=(name,id)=>{const k=norm(name);if(!k||!Object.hasOwn(roster.teams,id))throw Error("Invalid team alias");if(teams.has(k)&&teams.get(k)!==id)throw Error("Conflicting team label: "+name);teams.set(k,id);};
 for(const [id,n] of Object.entries(roster.teams))add(n,id);
 for(const [n,id] of Object.entries(aliases))add(n,id);
 for(const [n,id] of Object.entries(aliases)){for(const p of roster.players){if(String(p[2])!==id)continue;const k=norm(n)+":"+norm(p[1]);if(!idx.has(k))idx.set(k,new Map());idx.get(k).set(String(p[0])+":"+id,{athlete_id:String(p[0]),team_id:id});}}
 return idx;
}
module.exports={aliases,aliasIndex};
