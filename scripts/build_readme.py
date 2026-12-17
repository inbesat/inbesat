import importlib.util, sys
"""Rebuild README.md from the project lists in build_assets.py.  Run: python scripts/build_readme.py"""
spec=importlib.util.spec_from_file_location("b","scripts/build_assets.py");b=importlib.util.module_from_spec(spec);sys.modules["b"]=b;spec.loader.exec_module(b)
R="https://github.com/inbesat/"
def pic(name, alt, width="100%", attrs=""):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark/{name}.svg"/>'
            f'<img src="assets/light/{name}.svg" width="{width}" alt="{alt}"{attrs}/></picture>')
def ext(dark, light, alt, attrs=""):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{dark}"/>'
            f'<img src="{light}" alt="{alt}"{attrs}/></picture>')
BODY="Press+the+green+Submit+new+issue+button.+Your+move+is+already+in+the+title%2C+so+do+not+change+it."
def button(n):
    return (f'<a href="{R}inbesat/issues/new?title=drop%7C{n}&body={BODY}">'
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/game/dark/btn-{n}.svg"/>'
            f'<img src="assets/game/light/btn-{n}.svg" width="7%" alt="Drop a disc in column {n}"/></picture></a>')
buttons="".join(button(n) for n in range(1,8))
feat="\n\n".join(f'<a href="{R}{p["repo"]}">{pic(f"featured-{i}", p["name"]+": "+p["desc"])}</a>' for i,p in enumerate(b.FEATURED,1))
cards=[f'<a href="{R}{c[1]}">{pic(f"card-{i}", c[0]+": "+c[4], "49%")}</a>' for i,c in enumerate(b.COMPACT,1)]
rows="\n".join(" ".join(cards[i:i+2]) for i in range(0,len(cards),2))
sd="bg_color=00000000&title_color=eceae4&text_color=b0aea6&icon_color=ff6a33&border_color=30363d&ring_color=ff6a33"
sl="bg_color=00000000&title_color=1d1c1a&text_color=4f4d48&icon_color=e8541c&border_color=d6d3cb&ring_color=e8541c"
st="https://github-readme-stats.vercel.app/api?username=inbesat&show_icons=true&count_private=true&hide_rank=true&"
tl="https://github-readme-stats.vercel.app/api/top-langs/?username=inbesat&layout=compact&langs_count=6&"
kd="background=00000000&border=30363d&ring=ff6a33&fire=ff6a33&currStreakNum=eceae4&sideNums=eceae4&currStreakLabel=ff7d4d&sideLabels=b0aea6&dates=8f8d86&stroke=30363d"
kl="background=00000000&border=d6d3cb&ring=e8541c&fire=e8541c&currStreakNum=1d1c1a&sideNums=1d1c1a&currStreakLabel=b93c0c&sideLabels=4f4d48&dates=66645e&stroke=d6d3cb"
sk="https://streak-stats.demolab.com?user=inbesat&"
readme=f'''<a href="{R}">{pic("hero", "Inbesat. I build AI agents and the tools around them. Assistants that run on your own machine, a CLI coding agent written from scratch, and full-stack apps.")}</a>

{pic("h-work", "Selected work")}

{feat}

<p>
{rows}
</p>

{pic("h-stack", "Toolbox")}

{pic("stack", "TypeScript, Python, React, Next.js, Vite, Tailwind, FastAPI, Bun, PostgreSQL, SQLite")}

{pic("h-play", "Play")}

<p align="center"><sub>Press a number to drop a disc. GitHub opens a pre-filled issue: press Submit new issue, and an Action plays your move and the bot's reply, usually within a minute. You need a GitHub account.</sub></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/game/dark/board.svg"/><img src="assets/game/light/board.svg" width="100%" alt="Connect Four board, updated after every move"/></picture>

<p align="center">{buttons}</p>

{pic("h-activity", "Activity")}

<p align="center">
  {ext(st+sd, st+sl, "GitHub stats", ' height="170"')}
  {ext(tl+sd, tl+sl, "Most used languages", ' height="170"')}
</p>
<p align="center">
  {ext(sk+kd, sk+kl, "Contribution streak")}
</p>

{ext("profile-3d-contrib/profile-ink-dark.svg", "profile-3d-contrib/profile-ink-light.svg", "3D contribution calendar", ' width="100%"')}

{pic("footer", "That's the log so far.")}
'''
open("README.md","w",encoding="utf-8",newline="\n").write(readme)
print("readme ok")
