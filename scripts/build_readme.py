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
def ext(dark, light, alt, attrs=""):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{dark}"/>'
            f'<img src="{light}" alt="{alt}"{attrs}/></picture>')
feat="\n\n".join(f'<a href="{R}{p["repo"]}">{pic(f"featured-{i}", p["name"]+": "+p["desc"])}</a>' for i,p in enumerate(b.FEATURED,1))
def card(i, c):
    img = pic(f"card-{i}", c[0]+": "+c[4], "50%")
    return f'<a href="{c[1] if c[1].startswith("http") else R + c[1]}">{img}</a>' if c[1] else img   # no repo name = private, so no link
cards=[card(i,c) for i,c in enumerate(b.COMPACT,1)]
rows="<br/>\n".join("".join(cards[i:i+2]) for i in range(0,len(cards),2))
sd="bg_color=00000000&title_color=f0364a&text_color=b0aea6&icon_color=f0364a&border_color=30363d&ring_color=6f8fb8"
sl="bg_color=00000000&title_color=c9182b&text_color=4f4d48&icon_color=c9182b&border_color=d6d3cb&ring_color=2649a7"
st="https://github-readme-stats.vercel.app/api?username=inbesat&show_icons=true&count_private=true&hide_rank=true&custom_title=Inbesat%27s%20GitHub%20Stats&"
tl="https://github-readme-stats.vercel.app/api/top-langs/?username=inbesat&layout=compact&langs_count=6&"
kd="background=00000000&border=30363d&ring=f0364a&fire=f0364a&currStreakNum=eceae4&sideNums=eceae4&currStreakLabel=8aa8f2&sideLabels=b0aea6&dates=8f8d86&stroke=30363d"
kl="background=00000000&border=d6d3cb&ring=c9182b&fire=c9182b&currStreakNum=1d1c1a&sideNums=1d1c1a&currStreakLabel=1c3b8f&sideLabels=4f4d48&dates=66645e&stroke=d6d3cb"
sk="https://streak-stats.demolab.com?user=inbesat&"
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

<p align="center">
  {ext(st+sd, st+sl, "GitHub stats", ' height="170"')}
  {ext(tl+sd, tl+sl, "Most used languages", ' height="170"')}
</p>
<p align="center">
  {ext(sk+kd, sk+kl, "Contribution streak")}
</p>

{ext("profile-3d-contrib/profile-ink-dark.svg", "profile-3d-contrib/profile-ink-light.svg", "3D contribution calendar", ' width="100%"')}

{pic("footer", "Thanks for swinging by. Spider-Man swings over a skyline of my weekly contributions.")}
'''
open("README.md","w",encoding="utf-8",newline="\n").write(readme)
print("readme ok")
