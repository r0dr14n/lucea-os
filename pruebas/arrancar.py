#!/usr/bin/env python3
"""Arranca la ISO en una máquina virtual y guarda capturas.
Uso: arrancar.py imagen.iso carpeta [tecla]
Con «tecla», pulsa Enter en el selector para entrar en el escritorio."""
import json
import os
import socket
import subprocess
import sys
import time

iso, salida = sys.argv[1], os.path.abspath(sys.argv[2])
con_tecla = "tecla" in sys.argv[3:]
os.makedirs(salida, exist_ok=True)
enchufe = f"/tmp/lucea-qmp-{os.getpid()}"
firmware = next(p for p in ("/usr/share/ovmf/OVMF.fd", "/usr/share/OVMF/OVMF_CODE_4M.fd") if os.path.exists(p))
kvm = os.access("/dev/kvm", os.W_OK)
vm = subprocess.Popen([
    "qemu-system-x86_64", "-m", "8G", "-smp", "4", *(["-enable-kvm", "-cpu", "host"] if kvm else ["-cpu", "max"]),
    "-machine", "q35", "-drive", f"if=pflash,format=raw,readonly=on,file={firmware}",
    "-cdrom", iso, "-vga", "none", "-device", "virtio-vga", "-usb", "-device", "usb-kbd",
    "-nic", "user,model=virtio", "-display", "none", "-serial", f"file:{salida}/serie.txt",
    "-qmp", f"unix:{enchufe},server,nowait"])
try:
    for _ in range(50):
        if os.path.exists(enchufe):
            break
        time.sleep(.2)
    s = socket.socket(socket.AF_UNIX)
    s.connect(enchufe)
    f = s.makefile("rw")

    def qmp(orden, **args):
        f.write(json.dumps({"execute": orden, "arguments": args}) + "\n")
        f.flush()
        while True:
            r = json.loads(f.readline())
            if "return" in r or "error" in r:
                return r

    f.readline()
    qmp("qmp_capabilities")
    inicio = time.time()
    pulsada = False
    cola = []
    for n in range(66 if con_tecla else 48):  # de 4 a 5 minutos y medio, una captura cada 5 s
        time.sleep(5)
        t = int(time.time() - inicio)
        print(t, qmp("screendump", filename=f"{salida}/{t:03d}.png", format="png"), flush=True)
        if cola and t >= cola[0][0]:
            for k in cola.pop(0)[1]:
                qmp("send-key", keys=[{"type": "qcode", "data": k}])
                time.sleep(.25)
        if con_tecla and not pulsada:
            # El selector se reconoce por el botón verde de la A
            from PIL import Image
            img = Image.open(f"{salida}/{t:03d}.png").convert("RGB").resize((480, 270))
            if sum(1 for p in img.getdata() if abs(p[0] - 76) + abs(p[1] - 175) + abs(p[2] - 80) < 40) > 20:
                qmp("send-key", keys=[{"type": "qcode", "data": "ret"}])
                pulsada = True
                # Ya en el escritorio: abre el cajón, busca la tienda y la abre
                cola = [(t + 55, ["meta_l"]), (t + 65, list("tienda")), (t + 75, ["ret"]),
                        (t + 115, ["meta_l"]), (t + 122, ["pgdn"]), (t + 132, list("heroic")), (t + 140, ["ret"])]
                print("Selector visto: Enter", flush=True)
finally:
    vm.kill()
