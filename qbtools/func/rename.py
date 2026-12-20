import pathlib


# 将路径转换为绝对路径并解析，如果 exists 为 True，则确保路径存在，否则确保路径不存在
def _make_path(p: str | pathlib.Path, exists: bool) -> pathlib.Path:
    path = pathlib.Path(p)
    if not path.is_absolute():
        raise ValueError(f"路径必须是绝对路径: {path}")
    if exists:
        try:
            return path.resolve(True)  # strict要求路径存在
        except Exception as e:
            raise ValueError(f"来源路径不存在: {path}") from e
    else:
        if path.exists():
            raise ValueError(f"目标路径已存在: {path}")
        return path.resolve(False)


class HardlinkRenamer:
    operations: dict[pathlib.Path, pathlib.Path]
    all_ok: bool

    def __init__(self):
        self.operations = {}
        self.all_ok = False

    def pending(self, original: str | pathlib.Path, new: str | pathlib.Path):
        original = _make_path(original, True)
        new = _make_path(new, False)
        if original == new:
            return

        self.operations[original] = new

    def create_link(self):
        try:
            for original, new in self.operations.items():
                new.parent.mkdir(parents=True, exist_ok=True)
                new.hardlink_to(original)
            self.all_ok = True
        except:
            self.rollback()
            raise

    def rollback(self):
        self.all_ok = False
        for _, new in self.operations.items():
            if new.exists():
                new.unlink()

    # 将源文件删除，保留硬链接的新文件，完成批量重命名操作
    def commit(self):
        if not self.all_ok:
            raise RuntimeError("无法提交，因为硬链接创建未成功")
        for original in self.operations.keys():
            original.unlink()


class FolderMover:
    tool: HardlinkRenamer
    original: pathlib.Path
    new: pathlib.Path

    def __init__(self, original: str | pathlib.Path, new: str | pathlib.Path):
        self.tool = HardlinkRenamer()
        self.original = _make_path(original, True)
        self.new = _make_path(new, False)

        # 目标不能在来源里，反过来可以（拆除外层文件夹时）
        if self.new.is_relative_to(self.original):
            raise ValueError(f"目标路径不能在来源路径里: {self.new} 在 {self.original}")

    def pending(self):
        for file in self.original.rglob("*"):
            if not file.is_file():
                continue
            relative_path = file.relative_to(self.original)
            new_file = self.new / relative_path
            self.tool.pending(file, new_file)

    def create_link(self):
        self.tool.create_link()

    def rollback(self):
        self.tool.rollback()

    def commit(self):
        self.tool.commit()
