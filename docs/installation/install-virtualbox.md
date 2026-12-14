# Installing OBSYDIAN OS in VirtualBox (from the ISO)

You need only the file `OBSYDIAN-OS-<version>-x86_64.iso` (from the GitHub Actions artifact or a release; parts must be joined, see JOIN.txt).
Check it first: `sha256sum -c OBSYDIAN-OS-<version>-x86_64.iso.sha256`.

1. VirtualBox -> **New**. Name: OBSYDIAN OS. ISO Image: the file above. Type **Linux**, Version **Fedora (64-bit)**.
   Tick *Skip Unattended Installation*.
2. Hardware: **4096 MB RAM or more**, 2+ CPUs. Hard disk: **40 GB or more** (VDI is fine; created empty - nothing to convert).
3. **Settings -> System -> Motherboard: tick "Enable EFI (special OSes only)"** (required: the ISO and installed system boot via UEFI).
4. Settings -> Display: Graphics Controller **VMSVGA**, video memory 128 MB. Network: NAT is fine.
5. Start the VM. Choose **Install** in the boot menu. The graphical installer opens (language, keyboard, installation destination,
   timezone, user account). Select the virtual disk, confirm, wait for the installation to finish, then **Reboot** and remove the ISO
   (Devices -> Optical Drives -> Remove disk).
6. First boot: log in with the account you created. There is no default password; the root account is locked unless you set one.

Status: this procedure is **not yet verified in VirtualBox** (CI uses QEMU/UEFI). If any step differs, please report it.

# USB stick (physical PC)
Use a USB stick of 16 GB+. **This erases the stick.** Linux/macOS: `sudo dd if=OBSYDIAN-OS-<version>-x86_64.iso of=/dev/sdX bs=4M status=progress conv=fsync`
(replace /dev/sdX; double-check the device!). Windows: Rufus in *DD Image mode*. Boot the PC in UEFI mode and pick the USB stick in the boot menu.
Installing to a physical disk **erases whatever you select in the installer**; back up first. Secure Boot and specific hardware are **untested**.
