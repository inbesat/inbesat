import importlib.util, sys
sys.path.insert(0,"scripts")
"""Rebuild README.md from the project lists in build_assets.py.  Run: python scripts/build_readme.py"""
spec=importlib.util.spec_from_file_location("b","scripts/build_assets.py");b=importlib.util.module_from_spec(spec);sys.modules["b"]=b;spec.loader.exec_module(b)
R="https://github.com/inbesat/"
def pic(name, alt, width="100%", attrs=""):
    still="(prefers-reduced-motion: reduce)"; dark="(prefers-color-scheme: dark)"
    return (f'<picture><source media="{still} and {dark}" srcset="assets/dark/{name}-still.svg"/>'
            f'<source media="{still}" srcset="assets/light/{name}-still.svg"/>'
            f'<source media="{dark}" srcset="assets/dark/{name}.svg"/>'
            f'<img src="assets/light/{name}.svg" width="{width}" alt="{alt}"{attrs}/></picture>')
feat="\n\n".join(f'<a href="{R}{p["repo"]}">{pic(f"featured-{i}", p["name"]+": "+p["desc"])}</a>' for i,p in enumerate(b.FEATURED,1))
def card(i, c):
    img = pic(f"card-{i}", c[0]+": "+c[4], "50%")
    return f'<a href="{c[1] if c[1].startswith("http") else R + c[1]}">{img}</a>' if c[1] else img   # no repo name = private, so no link
cards=[card(i,c) for i,c in enumerate(b.COMPACT,1)]
rows="<br/>\n".join("".join(cards[i:i+2]) for i in range(0,len(cards),2))
days=[d for w in b.ACTIVITY["weeks"] for d in w]
busiest=max(days,key=lambda d:d[1])
activity_alt=(f"A year of contributions on a leaning web: every active day is a glass bead raised on silk, higher for busier days. "
              f"Busiest day: {b.ac.pretty(busiest[0])}. Spider-Man hangs above it and shoots webs at the top days.")
def banner(alt):
    still="(prefers-reduced-motion: reduce)"; dark="(prefers-color-scheme: dark)"
    return (f'<picture><source media="{still} and {dark}" srcset="assets/dark/banner-still.webp"/>'
            f'<source media="{still}" srcset="assets/light/banner-still.webp"/>'
            f'<source media="{dark}" srcset="assets/dark/banner.webp"/>'
            f'<img src="assets/light/banner.webp" width="100%" alt="{alt}"/></picture>')
readme=f'''<a href="{R}">{banner("Inbesat. Spider-Man swings through a city on a silk line.")}</a>

{pic("hero", "Inbesat. I build AI agents and the tools around them. A spider walks a web that holds my eight projects. Assistants that run on your own machine, a CLI coding agent written from scratch, and full-stack apps.")}

{pic("spidey", "Spider-sense: With great power comes great responsibility. Spider-Man hangs upside down from a silk thread on a red and blue web panel, next to a small spider lowering itself on its own silk.")}

{pic("h-work", "Selected work")}

{feat}

<p>
{rows}
</p>

{pic("h-stack", "Toolbox")}

{pic("stack", "TypeScript, Python, React, Next.js, Vite, Tailwind, FastAPI, Bun, PostgreSQL, SQLite")}

{pic("h-activity", "Activity")}

{pic("activity", activity_alt)}

{pic("footer", "Thanks for swinging by. Spider-Man swings over a skyline of my weekly contributions.")}
'''
open("README.md","w",encoding="utf-8",newline="\n").write(readme)
print("readme ok")
