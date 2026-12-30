#!/usr/bin/env python3
"""Instala Lucea OS en un disco virtual que ya tiene un Windows 11 de mentira y comprueba el resultado.
Uso (en Ubuntu, con sudo sin contraseña): instalar.py imagen.iso carpeta_de_capturas no|tpm|clave

1. Crea un disco con las particiones de Windows 11 y un hueco, y apunta la suma de cada una.
2. Arranca la ISO, instala en el hueco y vuelve a sumar: las de Windows tienen que ser idénticas.
3. Arranca del disco, entra en el escritorio y hace comprobaciones dentro.
4. Guarda una copia del sistema, arranca de ella y la recupera.
5. Todo eso con el arranque seguro encendido, después de añadir la clave de Lucea a la placa y reinstalar el núcleo.
6. Salta a Windows desde Lucea: su arranque de mentira va firmado por Microsoft, así que solo sale si se han puesto sus claves.
   Con «tpm», prueba además que se abre solo otra vez y que en otro PC pide la contraseña.
"""
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time

iso, sal, cifrado = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
AQUI = os.path.dirname(os.path.abspath(__file__))
T = f"/var/tmp/lucea-prueba-{cifrado}"
CLAVE = "clavelarga99"
os.makedirs(sal, exist_ok=True)
sh = lambda *o, **k: subprocess.run(o, check=True, text=True, capture_output=True, **k).stdout  # noqa: E731
sh("sudo", "rm", "-rf", T)
os.makedirs(T + "/plan")
mal = []


def prueba(nombre, bien, detalle=""):
    print(("BIEN  " if bien else "MAL   ") + nombre, detalle if not bien else "", flush=True)
    if not bien:
        mal.append(nombre)


# ------------------------------------------------------------ el disco con «Windows»
D = T + "/disco.img"
sh("truncate", "-s", "80G", D)
sh("sgdisk", "-n", "1:0:+100M", "-t", "1:EF00", "-c", "1:EFI system partition", "-n", "2:0:+16M", "-t", "2:0C01", "-c", "2:Microsoft reserved partition",
   "-n", "3:0:+6G", "-t", "3:0700", "-c", "3:Basic data partition", "-n", "4:-700M:0", "-t", "4:2700", D)
sh("sgdisk", "-A", "4:set:0", "-A", "4:set:63", D)


def lazo():
    return sh("sudo", "losetup", "-fP", "--show", D).strip()


def sumas():
    d = lazo()
    subprocess.run(["sudo", "udevadm", "settle"], check=False)
    try:
        return [sh("sudo", "sha256sum", f"{d}p{n}").split()[0] for n in (1, 2, 3, 4)], [
            {k: p.get(k) for k in ("start", "size", "type", "uuid", "name", "attrs")} for p in json.loads(sh("sfdisk", "--json", D))["partitiontable"]["partitions"]]
    finally:
        sh("sudo", "losetup", "-d", d)


d = lazo()
sh("sudo", "mkfs.vfat", "-F", "32", "-n", "SYSTEM", d + "p1")
sh("sudo", "mkfs.ntfs", "-Q", "-L", "Windows", d + "p3")
sh("sudo", "mkfs.ntfs", "-Q", "-L", "WinRE", d + "p4")
sh("sudo", "mkdir", "-p", T + "/m")
sh("sudo", "mount", d + "p1", T + "/m")
# Un arranque de mentira que enseña un menú, para ver que se llega a él
sh("sudo", "mkdir", "-p", T + "/m/EFI/Microsoft/Boot", T + "/m/EFI/ubuntu")
os.makedirs(T + "/firmados")
sh("apt-get", "download", "shim-signed", "grub-efi-amd64-signed", cwd=T + "/firmados")
for deb in glob.glob(T + "/firmados/*.deb"):
    sh("dpkg-deb", "-x", deb, T + "/firmados")
sh("sudo", "cp", sorted(glob.glob(T + "/firmados/usr/lib/shim/shimx64.efi.signed*"))[-1], T + "/m/EFI/Microsoft/Boot/bootmgfw.efi")
sh("sudo", "cp", T + "/firmados/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed", T + "/m/EFI/Microsoft/Boot/grubx64.efi")
sh("sudo", "tee", T + "/m/EFI/ubuntu/grub.cfg", input='set timeout=-1\nmenuentry "SOY WINDOWS DE MENTIRA" { true }\n')
sh("sudo", "umount", T + "/m")
sh("sudo", "losetup", "-d", d)
antes = sumas()

# ------------------------------------------------------------ lo que se ejecuta dentro
shutil.copy(os.path.join(AQUI, "../perfil/airootfs/usr/lib/lucea/instalador/motor"), T + "/plan/motor")
with open(T + "/plan/base.json", "w", encoding="utf-8") as f:
    json.dump({"modo": "hueco", "cifrado": cifrado, "clave": CLAVE, "nombre": "Adrián Prueba", "usuario": "adrian", "equipo": "pcprueba",
               "contrasena": "clave1234", "pedir_clave": False}, f)
guiones = {
    "p": r'''exec >/dev/ttyS0 2>&1
cp /mnt/motor /usr/lib/lucea/instalador/motor; chmod 755 /usr/lib/lucea/instalador/motor
efibootmgr -q -c -d /dev/vda -p 1 -L "Windows Boot Manager" -l '\EFI\Microsoft\Boot\bootmgfw.efi'
M=/usr/lib/lucea/instalador/motor
$M discos | tee /tmp/d.json
python3 - <<P
import json
d = next(x for x in json.load(open("/tmp/d.json"))["discos"] if x["disco"] == "/dev/vda")
assert d["windows"]
json.dump({**json.load(open("/mnt/base.json")), "disco": d["disco"], "hueco": d["huecos"][0]}, open("/tmp/p.json", "w"))
P
# Un plan que no cuadra no puede escribir nada
sed 's/"sectores": [0-9]*/"sectores": 77/' /tmp/p.json | $M instalar && echo LUCEA-MAL-ACEPTADO
date +%s; $M instalar < /tmp/p.json; echo "LUCEA-INSTALADO $?"; date +%s
efibootmgr
sync; echo LUCEA-FIN-p; sleep 2; poweroff
''',
    "q": r'''exec >/dev/ttyS0 2>&1
echo "=== DISCOS"; findmnt -no SOURCE,FSROOT,TARGET -t btrfs,vfat; lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT
echo "=== FALLOS"; systemctl --failed --no-legend --plain
echo "=== USUARIO"; id adrian; id lucea; hostname; sudo -l -U adrian | tail -2; cat /etc/lucea/arranque.conf | grep =; timedatectl | grep -i "local\|zone"
echo "=== SOBRAS"; ls /usr/lib/lucea/instalador /etc/polkit-1/rules.d/60-lucea-prueba.rules /etc/mkinitcpio.conf.d/archiso.conf /home; pacman -Q mkinitcpio-archiso
echo "=== PAQUETES"; pacman -Qkq lucea-os linux systemd | head; ls -la /boot /boot/loader/entries; pacman -Sy; pacman -Qu | head
echo "=== FLATPAK"; flatpak list --app --columns=application
echo "=== EXE"; PID=$(pgrep -u adrian -f shell/shell.py | head -1); mkdir -p /home/adrian/prueba; cp /mnt/x.exe /home/adrian/prueba/; chown -R adrian /home/adrian/prueba
cat > /tmp/exe.sh <<'X'
for m in application/vnd.microsoft.portable-executable application/x-msdownload application/x-msi; do gio mime $m | head -1; done
gio info -a standard::content-type ~/prueba/x.exe | tail -1; echo "$XDG_DATA_DIRS"
timeout 40 gio open ~/prueba/x.exe; sleep 38; flatpak ps --columns=application
X
sudo -u adrian env -i $(tr '\0' '\n' < /proc/$PID/environ | grep -E '^(HOME|PATH|USER|LANG|XDG_[A-Z_]*|WAYLAND_DISPLAY|DISPLAY|DBUS_SESSION_BUS_ADDRESS)=') sh /tmp/exe.sh; cat /var/lib/flatpak/overrides/com.usebottles.bottles; pkill -u adrian bottles; sudo -u adrian flatpak kill com.usebottles.bottles
echo "=== SEGURO"; cat /var/log/lucea-firma.txt; sbctl verify; /usr/lib/lucea/arranque-seguro activar; echo "activar $?"; sbctl status
pacman -S --noconfirm linux 2>&1 | tail -25; sbctl verify
echo "=== COPIA"; /usr/lib/lucea/instantanea; ls /boot/loader/entries /boot/lucea-copias
E=$(ls /boot/loader/entries | grep lucea-copia | tail -1); cat /boot/loader/entries/$E; bootctl set-oneshot "$E"; journalctl -b -p err --no-pager -o cat | sort | uniq -c | sort -rn | head -15
echo LUCEA-FIN-q; sync; sleep 1; systemctl reboot
''',
    "r": r'''exec >/dev/ttyS0 2>&1
echo "=== ARRANCADO DE"; findmnt -no FSROOT /; grep " / " /etc/fstab
sbctl status; echo "seguro $(od -An -tu1 -j4 -N1 /sys/firmware/efi/efivars/SecureBoot-*)"; uname -r; lsmod | grep -c nvidia
lucea-recuperar; echo "recuperar $?"
if grep -q tpm2-device /etc/lucea/linea-de-arranque; then echo malamala | /usr/lib/lucea/arranque-seguro tpm; echo "chip-mal $?"; echo CLAVELARGA | /usr/lib/lucea/arranque-seguro tpm; echo "chip $?"; fi
T=$(mktemp -d); mount -o subvolid=5 "$(findmnt -no SOURCE / | sed 's/\[.*//')" $T; ls $T; grep " / " $T/@/etc/fstab; umount $T
echo LUCEA-FIN-r; sync; sleep 1; systemctl start lucea-cambio@windows
'''}
for n, t in guiones.items():
    with open(f"{T}/plan/{n}", "w", encoding="utf-8") as f:
        f.write(t.replace("CLAVELARGA", CLAVE))
P = T + "/plan.img"
# Un programa de Windows de verdad: el lanzador que trae pip
shutil.copy(next(x for c in ("/usr/lib/python3", "/usr/share/python-wheels", "/usr/local/lib", "/opt") for x in glob.glob(c + "/**/distlib/t64.exe", recursive=True)), T + "/plan/x.exe")
sh("truncate", "-s", "40M", P)
sh("mkfs.vfat", P)
sh("mcopy", "-i", P, *(f"{T}/plan/{n}" for n in os.listdir(T + "/plan")), "::/")
shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", T + "/vars.fd")


# ------------------------------------------------------------ la máquina
class Maquina:
    def __init__(self, fase, con_iso, tpm="tpm"):
        self.fase, self.serie = fase, f"{T}/serie-{fase}.txt"
        os.makedirs(f"{T}/{tpm}", exist_ok=True)
        self.tpm = subprocess.Popen(["swtpm", "socket", "--tpm2", "--tpmstate", f"dir={T}/{tpm}", "--ctrl", f"type=unixio,path={T}/tpm.sock"])
        time.sleep(1)
        qmp = f"{T}/qmp-{fase}"
        self.vm = subprocess.Popen([
            "qemu-system-x86_64", "-m", "8G", "-smp", "4", "-enable-kvm", "-cpu", "host", "-machine", "q35,smm=on", "-global", "driver=cfi.pflash01,property=secure,value=on",
            "-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd", "-drive", f"if=pflash,format=raw,file={T}/vars.fd",
            "-chardev", f"socket,id=t,path={T}/tpm.sock", "-tpmdev", "emulator,id=tpm0,chardev=t", "-device", "tpm-crb,tpmdev=tpm0",
            "-drive", f"file={D},format=raw,if=none,id=d0,cache=unsafe,discard=unmap", "-device", "virtio-blk-pci,drive=d0,bootindex=2",
            "-drive", f"file={P},format=raw,if=none,id=d1", "-device", "virtio-blk-pci,drive=d1",
            *(["-drive", f"file={iso},format=raw,media=cdrom,readonly=on,if=none,id=c0", "-device", "ide-cd,drive=c0,bootindex=1"] if con_iso else []),
            "-vga", "none", "-device", "virtio-vga", "-usb", "-device", "usb-kbd", "-nic", "user,model=virtio", "-display", "none",
            "-serial", f"file:{self.serie}", "-qmp", f"unix:{qmp},server,nowait"])
        for _ in range(100):
            if os.path.exists(qmp):
                break
            time.sleep(.2)
        time.sleep(.5)
        s = socket.socket(socket.AF_UNIX)
        s.connect(qmp)
        self.f = s.makefile("rw")
        self.f.readline()
        self.orden("qmp_capabilities")
        self.inicio, self.n = time.time(), 0

    def orden(self, que, **args):
        self.f.write(json.dumps({"execute": que, "arguments": args}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r or "error" in r:
                return r

    def foto(self, nombre=""):
        self.n += 1
        ruta = f"{sal}/{self.fase}-{self.n:02d}-{int(time.time() - self.inicio):03d}{'-' + nombre if nombre else ''}.png"
        self.orden("screendump", filename=ruta, format="png")
        time.sleep(.3)
        return ruta

    def tecla(self, *k):
        self.orden("send-key", keys=[{"type": "qcode", "data": x} for x in k])
        time.sleep(.12)

    def escribir(self, texto):
        for c in texto:     # teclado español
            self.tecla(*{" ": ("spc",), "/": ("shift", "7"), "\n": ("ret",)}.get(c, (c,)))

    def selector(self, limite=150):
        """Espera a la pantalla de elección: se reconoce por el botón verde de la A."""
        from PIL import Image
        fin = time.time() + limite
        while time.time() < fin:
            r = self.foto("espera")
            img = Image.open(r).convert("RGB").resize((480, 270))
            if sum(1 for p in list(getattr(img, "get_flattened_data", img.getdata)()) if abs(p[0] - 76) + abs(p[1] - 175) + abs(p[2] - 80) < 40) > 20:
                return True
            os.remove(r)
            time.sleep(.4)
        self.foto("sin-selector")
        return False

    def esperar(self, marca, limite, cada=20):
        fin, foto = time.time() + limite, 0
        while time.time() < fin:
            if marca in self.leer():
                return True
            if time.time() - foto > cada:
                foto = time.time()
                self.foto()
            time.sleep(2)
        self.foto("se-acaba-el-tiempo")
        return False

    def leer(self):
        try:
            with open(self.serie, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def consola(self, guion, clave=None):
        """Abre una terminal y lanza un guion del disco auxiliar como administrador."""
        self.tecla("meta_l", "t")
        time.sleep(7)
        self.escribir("sudo mount /dev/vdb /mnt\n")
        if clave:
            time.sleep(1.5)
            self.escribir(clave + "\n")
        time.sleep(2)
        self.escribir(f"sudo sh /mnt/{guion}\n")
        time.sleep(1)
        self.foto("consola")

    def cerrar(self):
        self.vm.kill()
        self.vm.wait()
        self.tpm.kill()
        self.tpm.wait()
        shutil.copy(self.serie, f"{sal}/{self.fase}.txt")


m = Maquina("1-instalar", True)
try:
    prueba("La ISO llega al selector", m.selector())
    m.tecla("ret")
    time.sleep(55)
    m.tecla("meta_l")
    time.sleep(3)
    m.escribir("instalar")
    time.sleep(1.5)
    m.tecla("ret")
    time.sleep(7)
    m.foto("asistente")
    m.consola("p")
    prueba("El instalador acaba", m.esperar("LUCEA-FIN-p", 1200))
    t = m.leer()
    prueba("Rechaza un plan que no cuadra", "LUCEA-MAL-ACEPTADO" not in t and "El espacio libre ha cambiado" in t)
    prueba("Instala sin errores", "LUCEA-INSTALADO 0" in t, t[-1500:])
    prueba("Lucea OS arranca la primera y Windows sigue apuntado", bool(re.search(r"\* Lucea OS", t)) and "Windows Boot Manager" in t.split("LUCEA-INSTALADO")[-1])
    time.sleep(8)
finally:
    m.cerrar()
despues = sumas()
prueba("Las particiones de Windows son idénticas, byte a byte", antes[0] == despues[0])
prueba("Su sitio en la tabla no ha cambiado", all(p in despues[1] for p in antes[1]) and len(despues[1]) == 6, str(despues[1]))

if not mal:
    m = Maquina("2-arrancar", False)
    try:
        if cifrado == "clave":
            time.sleep(28)
            m.foto("pide-clave")
            m.escribir(CLAVE + "\n")
        prueba("Arranca del disco hasta el selector", m.selector())
        m.tecla("ret")
        time.sleep(45)
        m.foto("escritorio")
        m.consola("q", "clave1234")
        prueba("Comprobaciones dentro", m.esperar("LUCEA-FIN-q", 600))
        t = m.leer()
        prueba("Usuario y equipo", "uid=1000(adrian)" in t and ("no such user" in t or "no existe ese usuario" in t) and "pcprueba" in t and "windows=si" in t, t[-800:])
        prueba("sudo pide contraseña", "NOPASSWD" not in t)
        prueba("No queda nada del USB", t.split("=== SOBRAS")[-1].split("=== PAQUETES")[0].count("No such file") + t.split("=== SOBRAS")[-1].split("=== PAQUETES")[0].count("No existe") >= 3)
        prueba("Aplicaciones de Flathub", "com.heroicgameslauncher.hgl" in t)
        if cifrado != "no":
            prueba("Está cifrado", "crypto_LUKS" in t)
        if "LUCEA-FIN-q" not in t:
            raise SystemExit("FALLA: no se ha podido entrar en el escritorio instalado")
        prueba("Los .exe y .msi se abren con Bottles", t.split("=== EXE")[-1].split("=== SEGURO")[0].count("com.usebottles.bottles.desktop") == 3 and "com.usebottles.bottles\n" in t.split("=== EXE")[-1].split("=== SEGURO")[0], t.split("=== EXE")[-1][:600])
        prueba("Añade la clave a la placa", "activar 0" in t, t.split("=== SEGURO")[-1][:2500])
        prueba("El núcleo reinstalado queda firmado", "not signed" not in t.split("activar 0")[-1], t.split("activar 0")[-1][:2500])
        if cifrado != "no":     # con «tpm» también: el chip ha notado el cambio
            time.sleep(28)
            m.foto("pide-clave")
            m.escribir(CLAVE + "\n")
        prueba("Arranca de la copia", m.selector(200))
        m.tecla("ret")
        time.sleep(45)
        m.foto("copia")
        m.tecla("esc")
        time.sleep(2)
        m.consola("r", "clave1234")
        prueba("Recupera la copia", m.esperar("LUCEA-FIN-r", 120))
        t = m.leer().split("=== ARRANCADO DE")[-1]
        prueba("Era la copia y queda como sistema", "/@instantaneas/" in t and "recuperar 0" in t and "@averiada" in t, t)
        prueba("Con el arranque seguro encendido", "seguro 1" in t.replace("   ", " ").replace("  ", " "), t)
        if cifrado == "tpm":
            prueba("Se vuelve a atar al chip, y solo con la contraseña buena", "chip-mal 1" in t and "chip 0" in t, t)
        time.sleep(25)
        m.foto("windows")
    finally:
        m.cerrar()
    if cifrado == "tpm":
        m = Maquina("3-chip", False)
        try:
            prueba("Con el arranque seguro se abre solo otra vez", m.selector())
        finally:
            m.cerrar()
        m = Maquina("4-otro-pc", False, "tpm-de-otro-pc")
        try:
            time.sleep(35)
            m.foto("tiene-que-pedir-la-clave")
            m.escribir(CLAVE + "\n")
            prueba("En otro PC pide la contraseña y la acepta", m.selector())
        finally:
            m.cerrar()
sh("sudo", "rm", "-rf", T)
print("TODO BIEN" if not mal else "FALLA: " + "; ".join(mal))
sys.exit(bool(mal))
