from scene_c6 import main, Path, OUT

main()
p = (
    Path("viewer_template.html")
    .read_text()
    .replace("__DATA__", Path("webdata.json").read_text())
)
(OUT / "Views/C6_3D.html").write_text(p)
