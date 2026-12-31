# NanoDash

A running cube game based on Geometry Dash by RobTop Games for the iPod Nano 7th gen (nanoapps flash required), built with [NanoApps](https://github.com/nfzerox/NanoApps).

## Play

Tap to jump over spikes. After a crash, tap to restart.

## Install 0.1

Use a 7th-generation iPod nano with a compatible NanoApps resident and retailOS 1.1.2 (39A10023). Extract `NanoDash-0.1.zip`, copy `NanoDash.nanoapp` into the iPod’s `Apps` folder, then eject. This package does not modify firmware. The author reported that 0.1 runs on their Nano. Other configurations are untested.

## Build

 (Optional) Get the NanoApps checkout at the revision in `SDK-REVISION.txt` and an `arm-none-eabi-gcc` toolchain. This build used xPack GCC 15.2.1-1.1. Install Python dependencies `pyelftools` and `PyYAML`, then run

```sh
python build.py --sdk-repo PATH_TO_NANOAPPS --gcc PATH_TO_ARM_GCC --output NanoDash-0.1.zip
```

## Credits

NanoApps SDK and packaging resources are by the NanoApps contributors. Their MIT license is in `NanoApps-LICENSE.txt`. NanoDash uses original prototype graphics and patterns. It contains no official Geometry Dash assets or music and is not affiliated with its creators. Audio is not implemented in 0.1.
