from pathlib import Path

from mkdocs.structure.files import File


def on_files(files, config):
    root = Path(__file__).resolve().parent

    for number in range(1, 5):
        source = root / f"laboratory_work_{number}" / "docs"

        for path in source.rglob("*"):
            if path.is_file():
                uri = f"lab{number}/{path.relative_to(source).as_posix()}"
                files.append(File.generated(config, uri, abs_src_path=str(path)))

    return files
