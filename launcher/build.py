"""Build an AltCapture Windows x64 PE using LLVM's COFF assembler and PE ld.

Run on Linux x64 with Python 3, GCC, binutils and the LLVM shared library.
The assembler and PE linker produce the binary and its section headers.
"""
import ctypes
import ctypes.util
import re
import struct
import subprocess
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
APP = BASE.parent / "stage" / "app"
OUTPUT = APP.parent / "AltCapture.exe"

IMPORTS = {
    'KERNEL32.dll': ['GetModuleFileNameW', 'CreateMutexW', 'GetLastError', 'CloseHandle', 'CreateProcessW', 'WaitForSingleObject', 'GetExitCodeProcess', 'ExitProcess'],
    'USER32.dll': ['MessageBoxW'],
}


def imports_asm():
    lines = ['.section .idata$2,"dw"', '.balign 4']
    for i, dll in enumerate(IMPORTS):
        lines.extend([f'.rva .Llookup{i}', '.long 0, 0', f'.rva .Ldll{i}', f'.rva .Laddress{i}'])
    for section, table in (('4', 'lookup'), ('5', 'address')):
        lines += [f'.section .idata${section},"dw"', '.balign 8']
        for i, names in enumerate(IMPORTS.values()):
            lines.append(f'.L{table}{i}:')
            for name in names:
                if section == '5':
                    lines.extend([f'.globl {name}', f'{name}:'])
                lines.extend([f'.rva .Lhint_{name}', '.long 0'])
            lines.append('.quad 0')
    lines.append('.section .idata$6,"dr"')
    for i, (dll, names) in enumerate(IMPORTS.items()):
        lines.extend([f'.Ldll{i}:', f'.asciz "{dll}"'])
        for name in names:
            lines.extend(['.balign 2', f'.Lhint_{name}:', '.short 0', f'.asciz "{name}"'])
    return lines + ['.section .rdata,"dr"', '.balign 8', '.quad entry']


def icon_resources(folder, ico):
    reserved, kind, count = struct.unpack_from("<HHH", ico)
    assert reserved == 0 and kind == 1 and count
    icons = {}
    group = bytearray(ico[:6])
    for number in range(count):
        offset = 6 + 16 * number
        size, start = struct.unpack_from("<II", ico, offset + 8)
        icons[number + 1] = ico[start:start + size]
        group.extend(ico[offset:offset + 12] + struct.pack("<H", number + 1))

    tree = {3: {n: {1033: icon} for n, icon in icons.items()}, 14: {1: {1033: group}}}
    data = bytearray()
    addresses = []

    def directory(children):
        offset = len(data)
        data.extend(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, len(children)))
        data.extend(bytes(len(children) * 8))
        for index, (key, child) in enumerate(sorted(children.items())):
            if isinstance(child, dict):
                target = directory(child) | 0x80000000
            else:
                target = len(data)
                data.extend(struct.pack("<IIII", 0, len(child), 0, 0))
                addresses.append((target, len(data)))
                data.extend(child)
                data.extend(bytes((-len(data)) % 4))
            struct.pack_into("<II", data, offset + 16 + index * 8, key, target)
        return offset

    directory(tree)
    resource = folder / "icon.bin"
    resource.write_bytes(data)
    lines = ['.section .rsrc,"dr"', '.balign 4', '.Lresource:']
    cursor = 0
    for position, payload in sorted(addresses):
        lines.extend([f'.incbin "{resource}",{cursor},{position - cursor}', f'.rva .Lresource+{payload}'])
        cursor = position + 4
    lines.append(f'.incbin "{resource}",{cursor},{len(data) - cursor}')
    return lines


def source_asm(work):
    source = work / "windows.s"
    subprocess.run(["gcc", "-S", "-Os", "-mabi=ms", "-fshort-wchar", "-fPIE", "-ffreestanding", "-fno-builtin",
                    "-fno-ident", "-fno-stack-protector", "-mno-red-zone", "-fno-asynchronous-unwind-tables",
                    "-fno-unwind-tables", "-I", str(work), str(BASE / "windows.c"), "-o", str(source)], check=True)
    code = []
    for line in source.read_text().splitlines():
        item = line.strip()
        if item.startswith((".type", ".size", ".local", ".section\t.note.GNU-stack")):
            continue
        if item.startswith(".section\t.rodata"):
            code.append('.section .rdata,"dr"')
        elif item.startswith(".comm"):
            name, size, alignment = re.fullmatch(r"\.comm\s+(\w+),(\d+),(\d+)", item).groups()
            code.extend([".bss", f".balign {alignment}", f"{name}:", f".zero {size}"])
        else:
            code.append(line)
    return "\n".join(code + imports_asm() + icon_resources(work, (APP / "icono.ico").read_bytes())) + "\n"


def assemble(assembly, output):
    ptr, cstr, integer = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    path = next((path for v in (21, 20, 19, 18, 17, 16, 15, 14)
                 if (path := ctypes.util.find_library(f"LLVM-{v}"))), None)
    if not path:
        raise SystemExit("The LLVM shared library (libLLVM 14 or later) is required.")
    lib = ctypes.CDLL(path)

    def api(name, result, *parameters):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = result, parameters
        return fn

    for name in ("TargetInfo", "Target", "TargetMC", "AsmParser", "AsmPrinter"):
        api(f"LLVMInitializeX86{name}", None)()
    triple = b"x86_64-w64-windows-gnu"
    target, diagnostic = ptr(), cstr()
    if api("LLVMGetTargetFromTriple", integer, cstr, ctypes.POINTER(ptr), ctypes.POINTER(cstr))(
            triple, ctypes.byref(target), ctypes.byref(diagnostic)):
        raise RuntimeError(diagnostic.value.decode())
    module = api("LLVMModuleCreateWithName", ptr, cstr)(b"AltCapture")
    machine = api("LLVMCreateTargetMachine", ptr, ptr, cstr, cstr, cstr, integer, integer, integer)(
        target, triple, b"x86-64", b"", 2, 0, 0)
    try:
        api("LLVMSetTarget", None, ptr, cstr)(module, triple)
        source = assembly.encode()
        api("LLVMSetModuleInlineAsm2", None, ptr, cstr, ctypes.c_size_t)(module, source, len(source))
        if api("LLVMTargetMachineEmitToFile", integer, ptr, ptr, cstr, integer, ctypes.POINTER(cstr))(
                machine, module, str(output).encode(), 1, ctypes.byref(diagnostic)):
            raise RuntimeError(diagnostic.value.decode())
    finally:
        api("LLVMDisposeModule", None, ptr)(module)
        api("LLVMDisposeTargetMachine", None, ptr)(machine)


def verify_image_layout(image):
    """Check the section adjacency required by the Windows PE format."""
    data = image.read_bytes()
    pe, = struct.unpack_from('<I', data, 0x3c)
    assert data[:2] == b'MZ' and data[pe:pe + 4] == b'PE\0\0'
    machine, count = struct.unpack_from('<HH', data, pe + 4)
    assert machine == 0x8664 and count
    optional = pe + 24
    assert struct.unpack_from('<H', data, optional)[0] == 0x20b
    optional_length, = struct.unpack_from('<H', data, pe + 20)
    alignment, file_alignment = struct.unpack_from('<II', data, optional + 32)
    headers_size, = struct.unpack_from('<I', data, optional + 60)
    image_size, = struct.unpack_from('<I', data, optional + 56)
    assert alignment >= file_alignment > 0
    expected = (headers_size + alignment - 1) // alignment * alignment
    for index in range(count):
        location = optional + optional_length + index * 40
        section = data[location:location + 8].split(b'\0')[0].decode('ascii')
        size, address, disk_size, disk_offset = struct.unpack_from('<IIII', data, location + 8)
        assert address == expected, f'Non-adjacent PE section: {section} ({address:#x} != {expected:#x})'
        if disk_size:
            assert disk_offset >= headers_size and disk_offset % file_alignment == 0
            assert disk_offset + disk_size <= len(data)
        expected += (max(size, disk_size) + alignment - 1) // alignment * alignment
    assert expected == image_size


def build():
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        obj = work / "altcapture.obj"
        assemble(source_asm(work), obj)
        subprocess.run(["ld", "-mi386pep", "-e", "entry", "--subsystem", "windows", "--major-os-version", "6",
                        "--major-subsystem-version", "6", "--minor-image-version", "6", "--dynamicbase", "--nxcompat",
                        "--high-entropy-va", "--no-insert-timestamp", "-s", "-o", str(OUTPUT), str(obj)], check=True)
    verify_image_layout(OUTPUT)
    print(f"{OUTPUT.name}: {OUTPUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
