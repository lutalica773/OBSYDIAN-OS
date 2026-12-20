# Installing OBSYDIAN OS in VirtualBox (from the ISO)

You need only the file `OBSYDIAN-OS-<version>-x86_64.iso` (from the GitHub Actions artifact or a release; parts must be joined, see JOIN.txt).
Check it first: `sha256sum -c OBSYDIAN-OS-<version>-x86_64.iso.sha256`.

1. VirtualBox -> **New**. Name: OBSYDIAN OS. ISO Image: the file above. Type **Linux**, Version **Fedora (64-bit)**.
   Tick *Skip Unattended Installation*.
2. Hardware: **at least 6144 MB (6 GB) RAM, 8192 MB recommended**, 2+ CPUs. Hard disk: **30 GB or more** (VDI is fine; created empty - nothing to convert).
   Why: the CI installs succeeded with **6 GB RAM and a 24 GB disk** (the only combination tested so far). The installer keeps working files for the ~5 GB
   OS image in RAM, so too little RAM shows up as "not enough free space" even on a huge disk. VirtualBox's default (2 GB) is **too small**.
   The minimum RAM and disk are being measured in CI (`iso-probe`); this page will state them when that run exists.
3. **Settings -> System -> Motherboard: tick "Enable EFI (special OSes only)"** (required: the ISO and installed system boot via UEFI).
4. Settings -> Display: Graphics Controller **VMSVGA**, video memory 128 MB. Network: NAT is fine.
5. Start the VM. Choose **Install** in the boot menu. The graphical installer opens (language, keyboard, installation destination,
   timezone, user account). Select the virtual disk, confirm, wait for the installation to finish, then **Reboot** and remove the ISO
   (Devices -> Optical Drives -> Remove disk).
6. First boot: log in with the account you created. There is no default password; the root account is locked unless you set one.

## If the installer says "not enough free space"
1. Check **RAM first**: VM Settings -> System -> Base Memory -> 8192 MB (or at least 6144). Then reboot the VM into the ISO and try again. Changing the disk size does not help if RAM is the cause.
2. If you installed on this virtual disk before, the disk is no longer blank: choose the *reclaim space* option in the installer, or create a fresh empty disk.
3. Make sure EFI is enabled and the ISO is the only optical disk attached.
4. If it still fails, note **the exact message, the step where it appears (before pressing Begin Installation, or during the install), the VM's RAM and disk size**, and press Ctrl+Alt+F2 in the VM for a shell:
   `df -h /tmp /var/tmp /run` and `free -m` show what is full. Please report those values.

Status: this procedure is **not yet verified in VirtualBox** (CI uses QEMU/UEFI). If any step differs, please report it.

# USB stick (physical PC)
Use a USB stick of 16 GB+. **This erases the stick.** Linux/macOS: `sudo dd if=OBSYDIAN-OS-<version>-x86_64.iso of=/dev/sdX bs=4M status=progress conv=fsync`
(replace /dev/sdX; double-check the device!). Windows: Rufus in *DD Image mode*. Boot the PC in UEFI mode and pick the USB stick in the boot menu.
Installing to a physical disk **erases whatever you select in the installer**; back up first. Secure Boot and specific hardware are **untested**.
