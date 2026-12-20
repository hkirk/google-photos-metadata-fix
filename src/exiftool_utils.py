"""Write metadata into non-JPEG files (videos, PNG, HEIC, ...) using the `exiftool` command line tool."""
import shutil
import subprocess
from datetime import datetime, timezone
from typing import List, Optional

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".3gp", ".3g2", ".avi", ".mpg", ".mpeg", ".mts", ".m2ts", ".wmv", ".mkv"}


def is_available() -> bool:
    return shutil.which("exiftool") is not None


def is_video(ext: str) -> bool:
    return ext.lower() in VIDEO_EXTS


def _has_gps(geo: dict) -> bool:
    lat, lon = geo.get("latitude"), geo.get("longitude")
    return lat is not None and lon is not None and not (lat == 0 and lon == 0)


def build_args(path: str, ext: str, timestamp: int, md: dict) -> List[str]:
    args = ["exiftool", "-overwrite_original", "-m", "-q"]
    geo = md.get("geoData") or md.get("geoDataExif") or {}
    if is_video(ext):
        # QuickTime/MP4 dates are defined as UTC
        t = datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y:%m:%d %H:%M:%S")
        args += ["-api", "QuickTimeUTC=1"]
        for tag in ("CreateDate", "ModifyDate", "TrackCreateDate", "TrackModifyDate",
                    "MediaCreateDate", "MediaModifyDate"):
            args.append(f"-{tag}={t}")
        if _has_gps(geo):
            alt = geo.get("altitude") or 0
            loc = f"{geo['latitude']:+.6f}{geo['longitude']:+.6f}{alt:+.2f}CRS_WGS_84"
            args += [f"-Keys:GPSCoordinates={loc}", f"-UserData:GPSCoordinates={loc}"]
    else:
        t = datetime.fromtimestamp(timestamp).strftime("%Y:%m:%d %H:%M:%S")
        for tag in ("DateTimeOriginal", "CreateDate", "ModifyDate"):
            args.append(f"-{tag}={t}")
        if _has_gps(geo):
            lat, lon = geo["latitude"], geo["longitude"]
            args += [f"-GPSLatitude={abs(lat)}", f"-GPSLatitudeRef={'N' if lat >= 0 else 'S'}",
                     f"-GPSLongitude={abs(lon)}", f"-GPSLongitudeRef={'E' if lon >= 0 else 'W'}"]
            alt = geo.get("altitude")
            if alt:
                args += [f"-GPSAltitude={abs(alt)}", f"-GPSAltitudeRef={'0' if alt >= 0 else '1'}"]
    description: Optional[str] = md.get("description")
    if description:
        args.append(f"-ImageDescription={description}")
    return args + ["--", path]


def apply(path: str, ext: str, timestamp: int, md: dict) -> bool:
    """Returns True if exiftool reported success."""
    try:
        result = subprocess.run(build_args(path, ext, timestamp, md),
                                capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0
