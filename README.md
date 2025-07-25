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


You can also call the bat with some args 

// runs only on single character (look at dat_file_mappings.json to get valid character names)
./DRAG_ISO_HERE.bat ./path/to/iso --character Mario

// skips glb output
./DRAG_ISO_HERE.bat ./path/to/iso --blend-only 
