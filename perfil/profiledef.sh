#!/usr/bin/env bash
# shellcheck disable=SC2034
iso_name="vidra-os"
iso_label="VIDRA_01"
iso_publisher="Vidra OS (basado en Arch Linux)"
iso_application="Vidra OS, imagen de prueba"
iso_version="0.1.$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m%d)"
install_dir="arch"
bootmodes=('bios.syslinux' 'uefi.systemd-boot')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
# zstd ocupa algo más que xz, pero desde un USB se lee mucho más rápido
airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '15' '-b' '1M')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/etc/gshadow"]="0:0:400"
  ["/etc/sudoers.d"]="0:0:750"
  ["/etc/sudoers.d/10-vidra"]="0:0:440"
  ["/var/lib/AccountsService/users/vidra"]="0:0:600"
  ["/usr/lib/vidra/selector"]="0:0:755"
  ["/usr/lib/vidra/poner-modo"]="0:0:755"
  ["/usr/lib/vidra/cambiar"]="0:0:755"
  ["/usr/lib/vidra/preparar-imagen"]="0:0:755"
  ["/usr/lib/vidra/inicio-escritorio"]="0:0:755"
  ["/usr/bin/vidra-modo"]="0:0:755"
  ["/usr/bin/vidra-juego"]="0:0:755"
  ["/usr/bin/vidra-diagnostico"]="0:0:755"
  ["/usr/bin/steamos-session-select"]="0:0:755"
  ["/usr/bin/steamos-update"]="0:0:755"
  ["/usr/bin/jupiter-biosupdate"]="0:0:755"
  ["/usr/bin/steamos-polkit-helpers/steamos-update"]="0:0:755"
  ["/usr/bin/steamos-polkit-helpers/jupiter-biosupdate"]="0:0:755"
)
