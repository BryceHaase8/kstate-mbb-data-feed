"""Usage: python apply.py input.zip output.zip"""
from pathlib import Path
import sys,zipfile
base=Path(__file__).resolve().parent
def change(s,old,new):
    if s.count(old)!=1:raise ValueError('Unexpected V8 layout near '+old)
    return s.replace(old,new)
with zipfile.ZipFile(sys.argv[1]) as src:
    app=src.read('app.js').decode()
    html=src.read('index.html').decode()
    app=change(app,'return impact;\n    });\n}', 'return impact;\n    });\n  window.PortalSkillGrades?.attach?.(container,valid);\n}')
    app=change(app,'let roster2027RefreshInFlight = false;', 'let roster2027RefreshInFlight = false, rosterRefreshQueued = false;')
    app=change(app,'if(roster2027RefreshInFlight)return;', 'if(roster2027RefreshInFlight){rosterRefreshQueued=true;return;}')
    app=change(app,'finally{roster2027RefreshInFlight=false;}', '''finally{
    roster2027RefreshInFlight=false;
    if(rosterRefreshQueued){rosterRefreshQueued=false;void refreshRoster2027VerifiedBoxStats();}
  }''')
    html=change(html,'</head>','<link rel="stylesheet" href="rotation.css?v=1">\n</head>')
    for name in ['app.js','skill-grades.js']:
        marker='src="'+name
        prefix,rest=html.split(marker)
        html=prefix+marker+'?rotation=1'+('&'+rest[1:] if rest.startswith('?') else rest)
    updates={'app.js':app.encode(),'index.html':html.encode(),
             'skill-grades.js':(base/'skill-grades.js').read_bytes(),
             'rotation.css':(base/'rotation.css').read_bytes()}
    with zipfile.ZipFile(sys.argv[2],'x',zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            if name not in updates:dst.writestr(name,src.read(name))
        for name,data in updates.items():dst.writestr(name,data)
