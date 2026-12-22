import os, json
from datetime import datetime

import filedate
from progressbar import progressbar
from exif import Image as ImageExif, GpsAltitudeRef

from src import exiftool_utils, file_utils, sidecars

FIX_FILE_EXTENSIONS = None
CONVERT_HEIC_TO_JPG = None

# Files exiftool could not write metadata to
exiftool_failures = []
_warned_no_exiftool = False


def __to_dms(value: float):
    value = abs(value)
    deg = int(value)
    minutes_f = (value - deg) * 60
    minutes = int(minutes_f)
    seconds = round((minutes_f - minutes) * 60, 4)
    return (float(deg), float(minutes), seconds)


def __set_gps(image, geo: dict):
    lat, lon = geo.get("latitude"), geo.get("longitude")
    # Google writes 0.0/0.0 when there is no location
    if lat is None or lon is None or (lat == 0 and lon == 0):
        return
    image.gps_latitude = __to_dms(lat)
    image.gps_latitude_ref = "N" if lat >= 0 else "S"
    image.gps_longitude = __to_dms(lon)
    image.gps_longitude_ref = "E" if lon >= 0 else "W"
    alt = geo.get("altitude")
    if alt:
        image.gps_altitude = abs(alt)
        image.gps_altitude_ref = (GpsAltitudeRef.ABOVE_SEA_LEVEL if alt >= 0
                                  else GpsAltitudeRef.BELOW_SEA_LEVEL)


def __apply_exif(img_fname: str, dt: datetime, md: dict) -> bool:
    """Returns True if the capture date (DateTimeOriginal) was written."""
    fmt = "%Y:%m:%d %H:%M:%S"
    dt_str = dt.strftime(fmt)

    try:
        with open(img_fname, "rb") as f:
            image = ImageExif(f)
        date_ok = True
        for attr in ("datetime", "datetime_original", "datetime_digitized"):
            try:
                setattr(image, attr, dt_str)
            except Exception:
                if attr == "datetime_original":
                    date_ok = False
        try:
            __set_gps(image, md.get("geoData") or md.get("geoDataExif") or {})
        except Exception:
            pass
        description = md.get("description")
        if description:
            try:
                image.image_description = description
            except Exception:
                pass
        with open(img_fname, "wb") as f:
            f.write(image.get_file())
        return date_ok
    except Exception:
        return False


def __apply_os_metadata(img_fname: str, dt: datetime):
    fmt = "%Y.%m.%d %H:%M:%S"
    dt_str = dt.strftime(fmt)

    fdate = filedate.File(img_fname)
    fdate.set(
        created = dt_str,
	    modified = dt_str,
	    accessed = dt_str
    )


def apply_metadata(img_path: str, json_path: str):
    with open(json_path) as json_f:
        md = json.load(json_f)

    times = md.get("photoTakenTime", md.get("creationTime", {}))
    time_num = int(times.get("timestamp") or 0)
    if not time_num:
        return
    dt = datetime.fromtimestamp(time_num)

    ext = os.path.splitext(img_path)[1].lower()
    use_exiftool = ext not in (".jpg", ".jpeg")
    if not use_exiftool and not __apply_exif(img_path, dt, md):
        # The Python exif library cannot add dates to some JPEGs (e.g. with no Exif block)
        use_exiftool = True
    if use_exiftool and exiftool_utils.is_available():
        if not exiftool_utils.apply(img_path, ext, time_num, md):
            exiftool_failures.append(img_path)
    elif use_exiftool and ext not in (".jpg", ".jpeg"):
        global _warned_no_exiftool
        if not _warned_no_exiftool:
            print("WARNING: exiftool not found on PATH; non-JPEG files (videos, PNG, HEIC, ...) "
                  "will only get file dates, no embedded metadata.")
            _warned_no_exiftool = True
    __apply_os_metadata(img_path, dt)


def apply_image_fixes(file_pairs):
    for dirname in progressbar(file_pairs, redirect_stdout=True):
        print("Applying file fixes for directory:", dirname)
        for key in file_pairs[dirname]:
            pair = file_pairs[dirname][key]
            can_fix_extensions = FIX_FILE_EXTENSIONS and len(pair.get("images", set()))
            if CONVERT_HEIC_TO_JPG or can_fix_extensions:
                new_set = set()
                for img_fname in pair.get("images", set()):
                    img_path = f"{dirname}{'/' if dirname else ''}{img_fname}"
                    new_img_path = None
                    can_convert = CONVERT_HEIC_TO_JPG and file_utils.is_heic(img_path)
                    if can_convert:
                        new_img_path = file_utils.convert_heic_to_jpg(img_path)
                    elif can_fix_extensions:
                        new_img_path = file_utils.fix_incorrect_extension(img_path)
                    if new_img_path:
                        _, new_prefix, new_ext = file_utils.get_file_details(new_img_path)
                        new_img_fname = new_prefix + new_ext
                    else:
                        new_img_fname = None
                    new_set.add(new_img_fname or img_fname)
                pair["images"] = new_set


# Entry point for this script
def process_files_in_dir(path: str) -> int:
    files = file_utils.get_file_paths(path)
    root = path if os.path.isdir(path) else os.path.splitext(path)[0]
    renamed = sidecars.normalize_sidecars(root)
    copied = sidecars.copy_missing_sidecars(root)
    print(f"Sidecars normalized: {renamed}, copied from other folders: {copied}")
    files = file_utils.get_file_paths(root)
    file_pairs = file_utils.group_files_by_name(files)

    if FIX_FILE_EXTENSIONS or CONVERT_HEIC_TO_JPG:
        apply_image_fixes(file_pairs)

    imgs_modified = 0
    print("Applying metadata...")
    for dirname in progressbar(file_pairs, redirect_stdout=True):
        for key in file_pairs[dirname]:
            pair = file_pairs[dirname][key]
            if len(pair) < 2:
                continue
            for img in pair["images"]:
                apply_metadata(f"{dirname}{'/' if dirname else ''}{img}",
                               f"{dirname}{'/' if dirname else ''}{pair['json']}")
                imgs_modified += 1
            os.remove(f"{dirname}/{pair['json']}")
    if exiftool_failures:
        print(f"exiftool could not write metadata to {len(exiftool_failures)} file(s) "
              "(file dates were still set):")
        for f in exiftool_failures[:20]:
            print("  ", f)
    return imgs_modified


if __name__ == "__main__":
    raise Exception("Do not run the program from this file. Instead, run the run.py file.")
