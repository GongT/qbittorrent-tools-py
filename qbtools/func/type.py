from typing import Any

import bencode2

from qbtools.binary import binary, binary_auto
from qbtools.tools import debug


class FileInfo(binary_auto.AutomanticDictReader):
    path: binary.EncodedListReader[str]
    length: int


class TorrentInfo(binary_auto.AutomanticDictReader):
    # 根目录/文件名称 Root folder name (multi-file) or filename (single-file).
    name: str
    # 分片大小 Nominal piece size in bytes (e.g., 262144 for 256 KiB).
    piece_length: int
    # 分片哈希 Concatenated 20-byte SHA-1 hashes for every piece (length = 20 × num_pieces) in BitTorrent v1.
    pieces: bytes

    # 总大小 Total file size in bytes.
    length: int
    # 文件列表 List of files in the torrent (multi-file mode).
    files: binary.EncodedListReader[FileInfo]

    # ... 其他字段

    #     def getFileInfo(self) -> list[FileInfo]:
    #         if hasattr(self, "files"):
    #             result: list[FileInfo] = []
    #             for ele in self.files:
    #                 p: list[str] = ele.get("path", [])
    #                 path = filter_path_parts(getattr(self, "name", ""), *p)
    #                 length = ele.get("length", 0)
    #                 result.append(FileInfo(path=path, length=length))
    #             return result
    #         elif hasattr(self, "name") and hasattr(self, "length"):
    #             path = filter_path_parts(self.name)
    #             if path:
    #                 return [FileInfo(path=path, length=self.length)]
    #         return []

    def getFileNames(self) -> list[str]:
        if hasattr(self, "files"):
            # 多文件
            root = getattr(self, "name", "")
            result: list[str] = []
            for ele in self.files.raw_typed(FileInfo):
                # path[.utf-8] 相对于根目录的路径，需要join到一起，同时还需过滤其中可能存在的非法字符
                result.append(filter_path_parts(root, *ele.path.raw_typed(str)))
            return result
        elif hasattr(self, "name"):
            # 单文件
            r = filter_path_parts(self.name)
            if r:
                return [r]
        return []


class TorrentMetadata(binary_auto.AutomanticDictReader):
    # 种子数据，在qb里作为meta字段使用，其中只有info字段
    info: TorrentInfo


class LibtorrentResume(binary_auto.AutomanticDictReader):
    # 20-byte raw binary SHA-1 info-hash (plus info-hash2 32-byte SHA-256 for v2/hybrid torrents).
    info_hash: bytes
    # Piece completion bitmask/flags — 1 byte per piece (0x01 = have piece, 0x00 = missing; higher bits store priority/state flags).
    pieces: bytes
    # 1 byte per piece (0 = don't download, 1 = normal, 7 = max).
    piece_priority: bytes
    # Per-file download priority (0 = skip, 1 = normal, 6 = high, 7 = max).
    file_priority: binary.EncodedListReader[int]
    # Target download directory path.
    save_path: str
    # Custom/renamed relative file paths overriding the info dictionary paths.
    mapped_files: binary.EncodedListReader[str]
    # Pairs of [size_in_bytes, mtime_unix_timestamp] used to detect external file tampering.
    file_sizes: binary.EncodedListReader[tuple[int, int]]
    # Tracks partially downloaded pieces (piece index, bitmask of 16 KiB blocks, adler32 checksum).
    unfinished: binary.EncodedListReader[dict]
    # Cumulative byte counters.
    total_uploaded: int
    # Cumulative byte counters.
    total_downloaded: int
    # Unix timestamps.
    added_time: int
    # Unix timestamps.
    completed_time: int
    # Unix timestamps.
    last_seen_complete: int
    # Unix timestamps.
    last_upload: int
    # Unix timestamps.
    last_download: int
    # Elapsed durations in seconds.
    active_time: int
    # Elapsed durations in seconds.
    seeding_time: int
    # Elapsed durations in seconds.
    finished_time: int
    # Boolean flags (0 or 1).
    paused: int
    # Boolean flags (0 or 1).
    auto_managed: int
    # Boolean flags (0 or 1).
    sequential_download: int
    # Boolean flags (0 or 1).
    seed_mode: int
    # Boolean flags (0 or 1).
    super_seeding: int
    # Current tracker tiers (persists edits made after adding the torrent).
    trackers: binary.EncodedListReader[binary.EncodedListReader[str]]
    # Compact peer caches (6 bytes per IPv4 peer: 4-byte IP + 2-byte big-endian port; 18 bytes per IPv6 peer).
    peers: bytes
    # Compact peer caches (6 bytes per IPv4 peer: 4-byte IP + 2-byte big-endian port; 18 bytes per IPv6 peer).
    peers6: bytes
    # 种子内固定的名字，不可修改
    name: str


# qBittorrent 的resume文件内容，使用sqlite的时候无用（改为数据库字段）
class qBittorrentResume(LibtorrentResume):
    # qBittorrent's logical save path (supports both forward/backward slashes and Incomplete temp path handling).
    savePath: str
    # Temporary/incomplete download path if enabled.
    tempPath: str
    # Assigned category name.
    category: str
    # Assigned tag names.
    tags: binary.EncodedListReader[str]
    # Custom display name in the UI (empty if using default info.name).
    name: str
    # Share ratio limit scaled by 1000 (e.g., 2000 = 2.00, -2 = global default, -1 = unlimited).
    ratioLimit: int
    # Max seeding time in minutes (-2 = global, -1 = unlimited).
    seedingTimeLimit: int
    # Max inactive seeding time in minutes.
    inactiveSeedingTimeLimit: int
    # 1 if torrent has reached seeding state, 0 otherwise.
    seedStatus: int
    # Content layout flag (1 = create subfolder, 0 = don't create subfolder).
    hasRootFolder: int
    # "Original", "Subfolder", or "NoSubfolder".
    contentLayout: str
    # 1 if first/last piece priority is enabled.
    firstLastPiecePriority: int
    # "None", "MetadataReceived", or "FilesChecked".
    stopCondition: str


#     def __init__(self, data: dict[bytes, Any]):
#         for k, v in data.items():
#             key = binary.must_utf8(k)
#             v = binary.maybe_utf8(v)
#             if key.startswith("qBt-"):
#                 print("key = " + key)
#                 setattr(self, key[4:], v)
#                 del data[k]
#
#         super().__init__(data)


# 数据库中的一行
class TorrentEntry:
    id: int
    torrent_id: str
    queue_position: int
    name: str  # 可修改的标题
    category: str
    tags: str
    target_save_path: str
    download_path: str
    content_layout: str
    ratio_limit: int
    seeding_time_limit: int
    has_outer_pieces_priority: int
    has_seed_status: int
    operating_mode: str
    stopped: int
    stop_condition: str
    resume: LibtorrentResume
    metadata: TorrentMetadata
    inactive_seeding_time_limit: int
    ssl_certificate: str
    ssl_private_key: str
    ssl_dh_params: str
    share_limit_action: str
    comment: str

    def __init__(self, row: dict[str, Any]):
        encoding = row.get("encoding", "")
        for k, v in row.items():
            if v is None:
                continue
            if k == "libtorrent_resume_data":
                v = bencode2.bdecode(v)
                v = binary_auto.MakeDictReader(v, "resume", encoding)
                setattr(self, "resume", LibtorrentResume(v))
                continue
            elif k == "metadata":
                v = bencode2.bdecode(v)
                v = binary_auto.MakeDictReader(v, "metadata", encoding)
                setattr(self, k, TorrentMetadata(v))
                continue
            else:
                v = binary.maybe_utf8(v)

            setattr(self, k, v)

    def dump(self) -> str:
        return debug.debug_object(self.__dict__, "TorrentEntry")


def filter_path_parts(*parts: str) -> str:
    result: list[str] = []
    # pprint.pprint(parts)
    for part in parts:
        # 过滤掉空字符串和非法字符
        if not part:
            continue
        if "/" in part or "\\" in part:
            raise ValueError(f"异常路径（含有分隔符）: {part}")
        if part in (".", ".."):
            raise ValueError(f"异常路径（越界风险）: {part}")
        result.append(part)
    return "/".join(result)
