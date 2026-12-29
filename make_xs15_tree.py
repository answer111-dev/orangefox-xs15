import os, shutil, struct

SRC = r'C:\platform-tools\ofox_work\android_device_soyes_k80_bsp-main'
DST = r'C:\platform-tools\ofox_work\device_soyes_xs15'
BOOT = r'E:\XS15_firmware\boot.bin'

if os.path.exists(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)

def rep(path, old, new):
    data = open(path, 'r', encoding='utf-8').read()
    assert old in data, f'not found in {path}: {old[:60]}'
    open(path, 'w', encoding='utf-8', newline='\n').write(data.replace(old, new))

def rw(path, data):
    open(path, 'w', encoding='utf-8', newline='\n').write(data)

# 1. Extract kernel (zImage-dtb) from our dumped stock boot.img
d = open(BOOT, 'rb').read(8 * 1024 * 1024)
magic, ksize, kaddr, rsize, raddr, ssize, saddr, tags, page = struct.unpack_from('<8sIIIIIIII', d, 0)
assert magic == b'ANDROID!', 'bad boot magic'
kernel = d[page:page + ksize]
os.makedirs(os.path.join(DST, 'prebuilt'), exist_ok=True)
open(os.path.join(DST, 'prebuilt', 'zImage-dtb'), 'wb').write(kernel)
print(f'extracted kernel: {len(kernel)} bytes, ramdisk {rsize} bytes, page {page}')
dtbo = os.path.join(DST, 'prebuilt', 'dtbo.img')
if os.path.exists(dtbo):
    os.remove(dtbo)

# 2. BoardConfig.mk adaptations for XS15 (Android 8.1, non-SAR, 32-bit binder, header v0)
bc = os.path.join(DST, 'BoardConfig.mk')
rep(bc, 'SOYES XS18 Pro (k80_bsp', 'SOYES XS15 (xs15')
rep(bc, 'OrangeFox / TWRP 9.0 (32-bit ARM, A-only SAR, 16 MB recovery partition)',
        'OrangeFox / TWRP 9.0 (32-bit ARM, A-only non-SAR, 16 MB recovery partition)')
rep(bc, 'DEVICE_PATH := device/soyes/k80_bsp', 'DEVICE_PATH := device/soyes/xs15')
rep(bc, 'TARGET_BOOTLOADER_BOARD_NAME := k80_bsp', 'TARGET_BOOTLOADER_BOARD_NAME := xs15')
rep(bc, 'BOARD_BOOTIMG_HEADER_VERSION := 1', 'BOARD_BOOTIMG_HEADER_VERSION := 0')
rep(bc, 'BOARD_KERNEL_CMDLINE         := bootopt=64S3,32S1,32S1 buildvariant=user',
        'BOARD_KERNEL_CMDLINE         := bootopt=64S3,32S1,32S1 buildvariant=user')
rep(bc, 'BOARD_MKBOOTIMG_ARGS         += --os_version 9.0.0',
        'BOARD_MKBOOTIMG_ARGS         += --os_version 8.1.0')
rep(bc, 'BOARD_MKBOOTIMG_ARGS         += --os_patch_level 2020-04',
        'BOARD_MKBOOTIMG_ARGS         += --os_patch_level 2025-10')
rep(bc, 'BOARD_INCLUDE_RECOVERY_DTBO  := true\nBOARD_PREBUILT_DTBOIMAGE     := $(DEVICE_PATH)/prebuilt/dtbo.img',
        '# XS15 boot.img v0 has no embedded recovery DTBO\nBOARD_INCLUDE_RECOVERY_DTBO  := false')
rep(bc, 'BOARD_SYSTEMIMAGE_PARTITION_SIZE := 1719664640',
        'BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2147483648')
rep(bc, 'BOARD_VENDORIMAGE_PARTITION_SIZE := 1073741824',
        'BOARD_VENDORIMAGE_PARTITION_SIZE := 301989888')
rep(bc, 'BOARD_BUILD_SYSTEM_ROOT_IMAGE := true',
        'BOARD_BUILD_SYSTEM_ROOT_IMAGE := false\nTARGET_USES_64_BIT_BINDER := false')
rep(bc, 'TARGET_USES_64_BIT_BINDER := true\n', '')
rep(bc, 'PLATFORM_SECURITY_PATCH := 2020-04-05', 'PLATFORM_SECURITY_PATCH := 2025-10-05')
rep(bc, 'VENDOR_SECURITY_PATCH := 2020-04-05', 'VENDOR_SECURITY_PATCH := 2025-10-05')
rep(bc, 'PLATFORM_VERSION := 9.0.0', 'PLATFORM_VERSION := 8.1.0')
rep(bc, 'TARGET_RECOVERY_PIXEL_FORMAT := BGRA_8888', 'TARGET_RECOVERY_PIXEL_FORMAT := RGBA_8888')
rep(bc, 'TW_DEFAULT_BRIGHTNESS := 180', 'TW_DEFAULT_BRIGHTNESS := 160')

# 3. Product / launcher files
for old, new in [
    ('fox_k80_bsp.sh', 'fox_xs15.sh'),
]:
    os.rename(os.path.join(DST, old), os.path.join(DST, new))
for fname in ('fox_xs15.sh', 'omni_k80_bsp.mk', 'AndroidProducts.mk', 'device.mk', 'vendorsetup.sh', 'README.md'):
    p = os.path.join(DST, fname)
    s = open(p, 'r', encoding='utf-8').read()
    s = s.replace('k80_bsp', 'xs15').replace('XS18 Pro', 'XS15').replace('XS18Pro', 'XS15')
    s = s.replace('SOYES-k80_bsp', 'SOYES-XS15').replace('fox_k80_bsp', 'fox_xs15')
    s = s.replace('OF_QUICK_BACKUP_LIST="/boot;/recovery;/data;/system_root;/vendor;"',
                  'OF_QUICK_BACKUP_LIST="/boot;/recovery;/data;/system;/vendor;"')
    s = s.replace('export OF_USE_TWRP_SAR_DETECT=1', 'export OF_USE_TWRP_SAR_DETECT=0')
    s = s.replace('~6.78 MB kernel', '~5.3 MB kernel')
    rw(p, s)
os.rename(os.path.join(DST, 'omni_k80_bsp.mk'), os.path.join(DST, 'omni_xs15.mk'))

# 4. recovery.fstab - use XS15 paths / non-SAR / no FBE / no vbmeta
fstab = '''# mount point       fstype  device                                                                                      flags
/system             ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/system    flags=display="System";backup=1;wipeingui
/system_image       emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/system    flags=display="System Image";backup=1;flashimg=1
/vendor             ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/vendor    flags=display="Vendor";backup=1;wipeingui
/vendor_image       emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/vendor    flags=display="Vendor Image";backup=1;flashimg=1
/data               f2fs    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/userdata  flags=display="Data";encryptable=/dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/metadata
/cache              ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/cache     flags=display="Cache";backup=1;wipeingui;wipeduringfactoryreset
/protect_f          ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/protect1  flags=display="Protect F";backup=1;subpartitionof=/nvram
/protect_s          ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/protect2  flags=display="Protect S";backup=1;subpartitionof=/nvram
/nvdata             ext4    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/nvdata    flags=display="NVData";backup=1;subpartitionof=/nvram
/persistent         emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/frp       flags=display="FRP";backup=1
/nvram              emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/nvram     flags=display="NVRAM";backup=1;flashimg=1
/proinfo            emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/proinfo   flags=display="Proinfo";backup=1
/bootloader         emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/lk        flags=display="LK (Bootloader)";backup=1;flashimg=1
/bootloader2        emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/lk2       flags=display="LK2";backup=1
/misc               emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/para      flags=display="Misc (para)";backup=1
/boot               emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/boot      flags=display="Boot";backup=1;flashimg=1
/recovery           emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/recovery  flags=display="Recovery";backup=1;flashimg=1
/logo               emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/logo      flags=display="Logo";backup=1;flashimg=1
/expdb              emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/expdb     flags=display="ExpDB"
/secro              emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/secro     flags=display="SecRO";backup=1
/seccfg             emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/seccfg    flags=display="SecCfg";backup=1
/odmdtbo            emmc    /dev/block/platform/mtk-msdc.0/11120000.msdc0/by-name/odmdtbo   flags=display="ODMDTBO";backup=1;flashimg=1

# External storage & USB OTG
/external_sd        auto    /dev/block/mmcblk1p1          /dev/block/mmcblk1   flags=display="MicroSD";storage;wipeingui;removable
/usb_otg            auto    /dev/block/sda1               /dev/block/sda       flags=display="USB-OTG";storage;wipeingui;removable
'''
rw(os.path.join(DST, 'recovery.fstab'), fstab)

# 5. Workflow adaptations
wf = os.path.join(DST, '.github', 'workflows', 'build_ofox.yml')
s = open(wf, 'r', encoding='utf-8').read()
s = s.replace('Build OrangeFox Recovery (k80_bsp)', 'Build OrangeFox Recovery (xs15)')
s = s.replace('DEVICE_CODENAME: k80_bsp', 'DEVICE_CODENAME: xs15')
s = s.replace('DEVICE_PATH: device/soyes/k80_bsp', 'DEVICE_PATH: device/soyes/xs15')
s = s.replace('Verify prebuilt kernel and dtbo.img exist', 'Verify prebuilt kernel exists')
s = s.replace('for f in device_tree/prebuilt/zImage-dtb device_tree/prebuilt/dtbo.img; do',
              'for f in device_tree/prebuilt/zImage-dtb; do')
s = s.replace('source "$DEVICE_PATH/fox_k80_bsp.sh"', 'source "$DEVICE_PATH/fox_xs15.sh"')
s = s.replace('              --recovery_dtbo "$DEVICE_PATH/prebuilt/dtbo.img" \\\n', '')
s = s.replace('--header_version 1 \\', '--header_version 0 \\')
s = s.replace('--os_version 9.0.0 \\', '--os_version 8.1.0 \\')
s = s.replace('--os_patch_level 2020-04 \\', '--os_patch_level 2025-10 \\')
rw(wf, s)

print('Tree ready:', DST)
