# Traffic signal reel (Blender 4.5 LTS)

Every scene is built by script. From this folder:

```
python scripts/fetch_assets.py                                  # Poly Haven HDRI + asphalt (CC0)
blender -b -P scripts/build_hyderabad.py                        # blend/hyderabad_junction.blend (base for steps 0, 9, 10, 11)
blender -b -P scripts/step00_hook.py                            # blend/step00_hook.blend
blender -b blend/step00_hook.blend -P scripts/render.py -- --preview   # 3 stills at 50%
blender -b blend/step00_hook.blend -P scripts/render.py -- --full      # PNG sequence + renders/step00.mp4
```

Rendering uses OptiX, then CUDA, then CPU. `--full` resumes: frames already on disk are skipped.
`step00_hook.py` checks that no two vehicles overlap at any time (`-- --check` runs only the check).
