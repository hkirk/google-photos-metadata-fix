# Google Photos Metadata Fix

## Announcement: GUI Version

This project will eventually be deprecated and replaced with a GUI version called [Google Photos Takeout Util](https://github.com/joshua-holmes/google-photos-takeout-util). This project has been useful to a lot of people, but can be difficult to use if you're unfamiliar with Python environments (which are unnecessarily complicated). So keep an eye out for that!

## Disclaimers

This project has no affiliation with Google and is not endorsed by them. This is my own personal project that I made to solve a problem I had with Google Photos.

This project is also currently in development and might contain bugs. You are welcome to try it though, it may work for you! If it does not and you are interested in helping out, please create an "issue" for this project here in GitHub if you find a bug.

## What is this?

Are your photos out of order when you export them from Google Photos using Google Takeout?

This is because the photos Google exports does not come with the correct metadata embedded in the photos. Instead, the metadata comes in separate JSON files. But that's not very useful to you, is it?

This Python script inserts the correct metadata into each photo from the corresponding JSON file, then cleans up all the JSON files.

This script also converts all HEIC photos into JPEG photos, which is a more common file format for pictures. HEIC photos are an Apple-only file format for photos that will not be viewable on all devices. Any device will be able to view JPEG photos.

This project was inspired by [MetadataFixer.com](https://metadatafixer.com/), which is a paid version of the same thing. I am unaffiliated and wanted a free alternative, so I wrote this script.

## Dependencies

* python3 (3.11+) and pip3
* poetry (`pip3 install poetry`) or just `pip3 install exif filedate filetype Pillow pillow-heif progressbar2 python-dateutil python-utils Unidecode`
* [exiftool](https://exiftool.org) (recommended): needed to embed dates/GPS in videos, PNG, HEIC etc. Without it those files only get file dates. JPEGs work without it. Install with `apt install libimage-exiftool-perl` or `brew install exiftool`, and check with `exiftool -ver`.

## How to use it

1. Download all Takeout zips (`takeout-...-001.zip`, `-002.zip`, ...) into one folder.
2. Extract **all** of them into the **same** folder so they merge into one `Takeout/` tree. A photo's JSON sidecar can be in a different zip than the photo, so do not process zips one at a time:
```
$ mkdir merged && cd merged
$ for z in /path/to/takeout-*.zip; do unzip -o "$z"; done
```
3. Clone this repo and install dependencies:
```
$ git clone https://github.com/joshua-holmes/google-photos-metadata-fix.git
$ cd google-photos-metadata-fix
$ python3 -m venv .venv && source ./.venv/bin/activate
$ poetry install
```
4. Run it on the merged folder (a single zip also works). Set `TZ` to the timezone you took the photos in, since EXIF has no timezone field and the script otherwise uses this machine's timezone:
```
$ TZ=Europe/Copenhagen python3 run.py /path/to/merged
```
Answer the two prompts. **Answer `y` to fixing wrong file extensions**: Takeout has files like `.AVI`, `.heic` or `.webp` that are really MP4/JPEG, and exiftool cannot write metadata to them unless they are renamed. If a file's correct name already exists, it is skipped, never overwritten. Converting HEIC to JPG is optional.
5. Check the summary: it prints how many sidecars were matched and lists any files exiftool could not write. If it warns that exiftool is missing, install it and rerun.
6. Upload the contents of `merged/Takeout/Google Photos/`. Leftover `.json` files (sidecars for photos that are in other zips, and album `metadata.json`) are harmless. Remove them first with `find merged -name '*.json' -delete` if your uploader complains.

### If you ran with "fix extensions = no" by mistake
The sidecars of files exiftool could not write are already consumed, so a plain rerun does nothing. Restore them and rerun only the affected folders:
```
$ python3 tools/restore_mismatched_sidecars.py /path/to/merged '/path/to/takeout-*.zip'
$ while IFS= read -r d; do printf 'y\nn\n' | TZ=Europe/Copenhagen python3 run.py "$d"; done < mismatch_folders.txt
```

### What gets written
* Date taken, GPS (latitude, longitude, altitude) and description from the JSON sidecar, plus file modified/created dates.
* Photos with no sidecar anywhere keep whatever metadata they already have.
* The script modifies files in place. Keep your original zips until you have checked the result.

## Development
If you want to help make this project better, thank you! To utilize this repos testing environment:

1. (Optional) Run `poetry config virtualenvs.in-project true` to set Poetry to install the dependencies here in the project's repo, instead of in `~/.cache` somewhere. Be aware that this is a global Poetry setting. Lookup the Poetry documentation for more options if you desire.

2. Run `poetry install` to install dependencies

3. Run `poetry run pytest` to run all tests. `poetry run pytest ./src` will run only unit tests. `poetry run pytest ./tests` will run only integration tests. All tests are saved in a `**/tests` directory.

After you make changes in your own forked repo, feel free to make a pull request!

## Made by
Joshua Holmes<br/>
[jpholmes.com](https://www.jpholmes.com)<br/>
[linkedin.com/in/joshua-phillip-holmes](https://www.linkedin.com/in/joshua-phillip-holmes/)<br/>
[github.com/joshua-holmes](https://github.com/joshua-holmes)<br/>
[joshua.phillip.holmes@gmail.com](mailto:joshua.phillip.holmes@gmail.com)
