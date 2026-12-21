use std::{env, fs, path::PathBuf, process::Command};
fn main() {
    if env::var("TARGET").unwrap().ends_with("windows-msvc") {
        println!("cargo:rerun-if-changed=assets/Price3D.ico");
        let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
        let rc = out.join("icon.rc");
        let res = out.join("icon.res");
        fs::write(&rc, "1 ICON \"assets/Price3D.ico\"\n").unwrap();
        let kits =
            PathBuf::from(env::var_os("ProgramFiles(x86)").unwrap()).join(r"Windows Kits\10\bin");
        let tool = fs::read_dir(kits)
            .into_iter()
            .flatten()
            .flatten()
            .map(|d| d.path().join(r"x64\rc.exe"))
            .filter(|p| p.exists())
            .max()
            .unwrap_or_else(|| "rc.exe".into());
        assert!(Command::new(tool)
            .arg("/fo")
            .arg(&res)
            .arg(rc)
            .status()
            .unwrap()
            .success());
        println!("cargo:rustc-link-arg={}", res.display());
    }
}
