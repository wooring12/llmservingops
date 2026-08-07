#!/usr/bin/env python3
import copy
import hashlib
import io
import json
import os
import shutil
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = Path(os.environ.get("SLM_GPU_WORKSPACE", SCRIPT_DIR.parent))
BASE_TAR = BASE_DIR / "images/tars/rocky98-gpu-operator__v26.3.3-repack.tar"
TAR_DIR = Path(os.environ.get("SLM_GPU_TAR_DIR", BASE_DIR / "images/tars"))
SOURCE_TARS = {
    "container-toolkit": TAR_DIR / "nvcr.io_nvidia_k8s_container-toolkit__v1.19.1.tar",
    "k8s-device-plugin": TAR_DIR / "nvcr.io_nvidia_k8s-device-plugin__v0.19.3.tar",
    "node-feature-discovery": TAR_DIR / "registry.k8s.io_nfd_node-feature-discovery__v0.18.3.tar",
    "k8s-mig-manager": TAR_DIR / "nvcr.io_nvidia_cloud-native_k8s-mig-manager__v0.14.2.tar",
}
WORK_DIR = Path(os.environ.get("SLM_GPU_WORK_DIR", BASE_DIR / ".build-work/manual"))


COMPONENTS = [
    {
        "key": "container-toolkit",
        "repo": "127.0.0.1:18091/slm/rocky98-container-toolkit",
        "tag": "v1.19.1-repack",
        "source_image": "nvcr.io/nvidia/k8s/container-toolkit:v1.19.1",
        "summary": "NVIDIA Container Toolkit installer repackaged on Rocky Linux 9.8 base",
        "copy_paths": ["/work", "/artifacts", "/busybox", "/licenses", "/etc/ssl"],
        "env": [
            "container=oci",
            "PATH=/work:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/busybox",
            "SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt",
            "OPENSSL_CONF=/etc/ssl/openssl-nofips.cnf",
            "OPENSSL_MODULES=/usr/lib64/ossl-modules",
            "LD_LIBRARY_PATH=/lib64",
            "NVIDIA_DISABLE_REQUIRE=true",
            "NVIDIA_VISIBLE_DEVICES=void",
            "NVIDIA_DRIVER_CAPABILITIES=utility",
        ],
        "user": "0:0",
        "workdir": "/work",
        "entrypoint": ["/work/nvidia-ctk-installer"],
        "cmd": None,
        "labels": {
            "name": "NVIDIA Container Toolkit - Rocky Linux 9.8 repackaged",
            "vendor": "NVIDIA / locally repackaged",
            "version": "v1.19.1-rocky9.8",
        },
    },
    {
        "key": "k8s-device-plugin",
        "repo": "127.0.0.1:18091/slm/rocky98-k8s-device-plugin",
        "tag": "v0.19.3-repack",
        "source_image": "nvcr.io/nvidia/k8s-device-plugin:v0.19.3",
        "summary": "NVIDIA Kubernetes Device Plugin and GFD repackaged on Rocky Linux 9.8 base",
        "copy_paths": [
            "/usr/bin/nvidia-device-plugin",
            "/usr/bin/gpu-feature-discovery",
            "/usr/bin/config-manager",
            "/usr/bin/mps-control-daemon",
            "/usr/bin/shelless_ulimit_amd64",
            "/usr/bin/sleep_amd64",
            "/busybox",
            "/licenses",
            "/etc/ssl",
        ],
        "env": [
            "container=oci",
            "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/busybox",
            "SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt",
            "OPENSSL_CONF=/etc/ssl/openssl-nofips.cnf",
            "OPENSSL_MODULES=/usr/lib64/ossl-modules",
            "LD_LIBRARY_PATH=/lib64",
            "NVIDIA_DISABLE_REQUIRE=true",
            "NVIDIA_VISIBLE_DEVICES=all",
            "NVIDIA_DRIVER_CAPABILITIES=compute,utility",
        ],
        "user": "0:0",
        "workdir": "/app",
        "entrypoint": ["nvidia-device-plugin"],
        "cmd": None,
        "labels": {
            "name": "NVIDIA Device Plugin - Rocky Linux 9.8 repackaged",
            "vendor": "NVIDIA / locally repackaged",
            "version": "v0.19.3-rocky9.8",
        },
    },
    {
        "key": "node-feature-discovery",
        "repo": "127.0.0.1:18091/slm/rocky98-node-feature-discovery",
        "tag": "v0.18.3-repack",
        "source_image": "registry.k8s.io/nfd/node-feature-discovery:v0.18.3",
        "summary": "Node Feature Discovery repackaged on Rocky Linux 9.8 base",
        "copy_paths": ["/usr/bin", "/etc/kubernetes/node-feature-discovery"],
        "env": [
            "container=oci",
            "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "GRPC_GO_LOG_SEVERITY_LEVEL=INFO",
        ],
        "user": "65534:65534",
        "workdir": "/",
        "entrypoint": None,
        "cmd": None,
        "labels": {
            "name": "Node Feature Discovery - Rocky Linux 9.8 repackaged",
            "vendor": "Kubernetes SIG Node / locally repackaged",
            "version": "v0.18.3-rocky9.8",
        },
    },
    {
        "key": "k8s-mig-manager",
        "repo": "127.0.0.1:18091/slm/rocky98-k8s-mig-manager",
        "tag": "v0.14.2-repack",
        "source_image": "nvcr.io/nvidia/cloud-native/k8s-mig-manager:v0.14.2",
        "summary": "NVIDIA MIG Manager repackaged on Rocky Linux 9.8 base",
        "copy_paths": [
            "/usr/bin/nvidia-mig-manager",
            "/usr/bin/nvidia-mig-parted",
            "/usr/bin/nvidia-ctk",
            "/usr/bin/shelless_ulimit_amd64",
            "/usr/bin/sleep_amd64",
            "/busybox",
            "/etc/ssl",
        ],
        "env": [
            "container=oci",
            "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/busybox",
            "SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt",
            "OPENSSL_CONF=/etc/ssl/openssl-nofips.cnf",
            "OPENSSL_MODULES=/usr/lib64/ossl-modules",
            "LD_LIBRARY_PATH=/lib64",
            "NVIDIA_DISABLE_REQUIRE=true",
            "NVIDIA_VISIBLE_DEVICES=all",
            "NVIDIA_MIG_CONFIG_DEVICES=all",
            "NVIDIA_DRIVER_CAPABILITIES=utility",
        ],
        "user": "0:0",
        "workdir": "/app",
        "entrypoint": ["nvidia-mig-manager"],
        "cmd": None,
        "labels": {
            "name": "NVIDIA MIG Manager - Rocky Linux 9.8 repackaged",
            "vendor": "NVIDIA / locally repackaged",
            "version": "v0.14.2-rocky9.8",
        },
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ensure_clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def extract_image_rootfs(src_tar: Path, out_root: Path) -> None:
    ensure_clean_dir(out_root)
    with tarfile.open(src_tar) as tf:
        manifest = json.load(tf.extractfile("manifest.json"))[0]
        for layer in manifest["Layers"]:
            member = tf.getmember(layer)
            layer_file = tf.extractfile(member)
            if layer_file is None:
                continue
            with tarfile.open(fileobj=layer_file) as layer_tf:
                for layer_member in layer_tf.getmembers():
                    try:
                        layer_tf.extract(layer_member, out_root)
                    except (FileExistsError, IsADirectoryError, RecursionError):
                        # 일부 NVIDIA distroless 계열 레이어는 /var/run 같은 링크가
                        # 레이어별로 충돌할 수 있음. 재패키징 대상 파일과 무관하면 건너뜀.
                        continue


def copy_path(src_root: Path, dst_root: Path, abs_path: str) -> None:
    rel = abs_path.lstrip("/")
    src = src_root / rel
    dst = dst_root / rel
    if not src.exists() and not src.is_symlink():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir() and not src.is_symlink():
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, symlinks=True)
    elif src.is_symlink():
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        os.symlink(os.readlink(src), dst)
    else:
        shutil.copy2(src, dst, follow_symlinks=False)


def iter_tar_paths(root: Path):
    all_paths = sorted(root.rglob("*"), key=lambda p: str(p.relative_to(root)))
    dirs = [p for p in all_paths if p.is_dir() and not p.is_symlink()]
    others = [p for p in all_paths if not (p.is_dir() and not p.is_symlink())]
    return dirs + others


def add_path_to_tar(tf: tarfile.TarFile, root: Path, path: Path) -> None:
    rel = str(path.relative_to(root))
    st = path.lstat()
    info = tarfile.TarInfo(rel)
    info.mode = st.st_mode & 0o7777
    info.uid = st.st_uid
    info.gid = st.st_gid
    info.uname = ""
    info.gname = ""
    info.mtime = 0
    if path.is_symlink():
        info.type = tarfile.SYMTYPE
        info.linkname = os.readlink(path)
        tf.addfile(info)
    elif path.is_dir():
        info.type = tarfile.DIRTYPE
        tf.addfile(info)
    else:
        info.size = st.st_size
        with path.open("rb") as f:
            tf.addfile(info, f)


def create_layer_tar(layer_root: Path, out_layer: Path) -> str:
    with tarfile.open(out_layer, "w", format=tarfile.PAX_FORMAT) as tf:
        for path in iter_tar_paths(layer_root):
            add_path_to_tar(tf, layer_root, path)
    return sha256_file(out_layer)


def read_base_metadata():
    with tarfile.open(BASE_TAR) as tf:
        manifest = json.load(tf.extractfile("manifest.json"))[0]
        cfg_name = manifest["Config"]
        cfg = json.load(tf.extractfile(cfg_name))
    return manifest, cfg


def copy_base_layers(out_tf: tarfile.TarFile, base_layers):
    with tarfile.open(BASE_TAR) as base_tf:
        prefixes = {layer.split("/", 1)[0] for layer in base_layers}
        for member in base_tf.getmembers():
            if any(member.name == p or member.name.startswith(p + "/") for p in prefixes):
                fileobj = base_tf.extractfile(member) if member.isfile() else None
                out_tf.addfile(member, fileobj)


def make_config(base_cfg, component, custom_diff_id):
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    cfg = copy.deepcopy(base_cfg)
    cfg["created"] = now
    cfg["architecture"] = "amd64"
    cfg["os"] = "linux"
    cfg["rootfs"] = {
        "type": "layers",
        "diff_ids": base_cfg["rootfs"]["diff_ids"][:2] + [f"sha256:{custom_diff_id}"],
    }
    labels = {
        "org.opencontainers.image.base.name": "rockylinux/rockylinux:9.8",
        "source.image": component["source_image"],
        "summary": component["summary"],
        "repack.scope": "slm-required-gpu-operator-component",
    }
    labels.update(component["labels"])
    cfg["config"] = {
        "Hostname": "",
        "Domainname": "",
        "User": component["user"],
        "AttachStdin": False,
        "AttachStdout": False,
        "AttachStderr": False,
        "Tty": False,
        "OpenStdin": False,
        "StdinOnce": False,
        "Env": component["env"],
        "Cmd": component["cmd"],
        "Image": "",
        "Volumes": None,
        "WorkingDir": component["workdir"],
        "Entrypoint": component["entrypoint"],
        "OnBuild": None,
        "Labels": labels,
    }
    cfg["history"] = [
        {"created": now, "created_by": "KIWI 10.2.44"},
        {
            "created": now,
            "created_by": "/bin/sh -c dnf -y update && dnf -y install required runtime packages",
        },
        {
            "created": now,
            "created_by": f"manual repack copy from {component['source_image']}",
        },
    ]
    return cfg


def add_bytes_member(tf: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o644
    info.mtime = 0
    tf.addfile(info, io.BytesIO(data))


def add_file_member(tf: tarfile.TarFile, name: str, src: Path, mode=0o644) -> None:
    st = src.stat()
    info = tarfile.TarInfo(name)
    info.size = st.st_size
    info.mode = mode
    info.mtime = 0
    with src.open("rb") as f:
        tf.addfile(info, f)


def add_dir_member(tf: tarfile.TarFile, name: str) -> None:
    info = tarfile.TarInfo(name.rstrip("/") + "/")
    info.type = tarfile.DIRTYPE
    info.mode = 0o755
    info.mtime = 0
    tf.addfile(info)


def build_component(component, base_manifest, base_cfg):
    src_root = WORK_DIR / component["key"] / "source-root"
    marker = WORK_DIR / component["key"] / ".source-root.complete"
    layer_root = WORK_DIR / component["key"] / "layer-root"
    layer_tar = WORK_DIR / component["key"] / "layer.tar"
    ensure_clean_dir(layer_root)
    if not marker.exists():
        extract_image_rootfs(SOURCE_TARS[component["key"]], src_root)
        marker.write_text("ok\n", encoding="utf-8")
    for path in component["copy_paths"]:
        copy_path(src_root, layer_root, path)

    layer_tar.parent.mkdir(parents=True, exist_ok=True)
    custom_diff_id = create_layer_tar(layer_root, layer_tar)
    layer_id = sha256_file(layer_tar)
    cfg = make_config(base_cfg, component, custom_diff_id)
    cfg_bytes = json.dumps(cfg, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    cfg_id = sha256_bytes(cfg_bytes)
    cfg_name = f"{cfg_id}.json"
    custom_layer = f"{layer_id}/layer.tar"
    base_layers = base_manifest["Layers"][:2]
    manifest = [
        {
            "Config": cfg_name,
            "RepoTags": [f"{component['repo']}:{component['tag']}"],
            "Layers": base_layers + [custom_layer],
        }
    ]
    repositories = {component["repo"]: {component["tag"]: cfg_id}}

    out_tar = TAR_DIR / f"{component['repo'].split('/')[-1]}__{component['tag']}.tar"
    with tarfile.open(out_tar, "w") as out_tf:
        copy_base_layers(out_tf, base_layers)
        add_dir_member(out_tf, layer_id)
        add_bytes_member(out_tf, f"{layer_id}/VERSION", b"1.0")
        add_bytes_member(
            out_tf,
            f"{layer_id}/json",
            json.dumps({"id": layer_id, "created": cfg["created"]}, separators=(",", ":")).encode("utf-8"),
        )
        add_file_member(out_tf, custom_layer, layer_tar, mode=0o644)
        add_bytes_member(out_tf, cfg_name, cfg_bytes)
        add_bytes_member(out_tf, "manifest.json", json.dumps(manifest, indent=2).encode("utf-8"))
        add_bytes_member(out_tf, "repositories", json.dumps(repositories, indent=2).encode("utf-8"))

    sha_path = Path(str(out_tar) + ".sha256")
    sha_path.write_text(f"{sha256_file(out_tar)}  {out_tar}\n", encoding="utf-8")
    print(f"created {out_tar}")


def main():
    base_manifest, base_cfg = read_base_metadata()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    for component in COMPONENTS:
        build_component(component, base_manifest, base_cfg)


if __name__ == "__main__":
    main()
