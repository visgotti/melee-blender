Script works by just calling a bunch of shitty vibe coded bat files and python scripts. Just drag your iso to "DRAG_ISO_HERE.bat" and it should 'just' work. 

> iso-export - uses mextool - https://github.com/akaneia/mexTool
  - extracts .dat files from melee iso

> hsdraw-export - uses HSDLib - https://github.com/Ploaj/HSDLib
  - extracts .smd and .dae files from .dat files
  - extracts .anim files from .dat files

> final-export 
  - merges .smd and .dae files into single .blend file
  - imports anim files into blend project
  - exports blend project to glb format (works well with godot)


Some characters are broken and the script will not even try. They're in broken_characters.json. If you want to update the dat_file_mappings.json it's important to keep the json structure spaced/formatted exactly the same. The .bat file parses it in a super janky way that was vibe coded and I don't care enough to fix it since it works and these values should be static anyway. 