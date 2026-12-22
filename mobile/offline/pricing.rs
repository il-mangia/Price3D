#![feature(no_core, lang_items)]
#![allow(internal_features)]
#![no_core]
#[lang = "pointee_sized"]
trait PointeeSized {}
#[lang = "meta_sized"]
trait MetaSized: PointeeSized {}
#[lang = "sized"]
trait Sized: MetaSized {}
#[lang = "copy"]
trait Copy {}
impl Copy for f64 {}
#[lang = "mul"]
trait Mul<Rhs = Self> {
    type Output;
    fn mul(self, other: Rhs) -> Self::Output;
}
impl Mul for f64 {
    type Output = f64;
    fn mul(self, b: f64) -> f64 {
        self * b
    }
}
#[lang = "add"]
trait Add<Rhs = Self> {
    type Output;
    fn add(self, other: Rhs) -> Self::Output;
}
impl Add for f64 {
    type Output = f64;
    fn add(self, b: f64) -> f64 {
        self + b
    }
}
#[lang = "div"]
trait Div<Rhs = Self> {
    type Output;
    fn div(self, other: Rhs) -> Self::Output;
}
impl Div for f64 {
    type Output = f64;
    fn div(self, b: f64) -> f64 {
        self / b
    }
}
#[lang = "sub"]
trait Sub<Rhs = Self> {
    type Output;
    fn sub(self, other: Rhs) -> Self::Output;
}
impl Sub for f64 {
    type Output = f64;
    fn sub(self, b: f64) -> f64 {
        self - b
    }
}

// Stateless JNI methods. The first two arguments are JNIEnv and jclass.
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_material(
    _: usize,
    _: usize,
    price: f64,
    grams: f64,
) -> f64 {
    price * grams / 1000.
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_energy(
    _: usize,
    _: usize,
    hours: f64,
    kw: f64,
    kwh: f64,
) -> f64 {
    hours * kw * kwh
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_depreciation(
    _: usize,
    _: usize,
    hours: f64,
    machine: f64,
    life: f64,
) -> f64 {
    hours * machine / life
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_amount(
    _: usize,
    _: usize,
    qty: f64,
    rate: f64,
) -> f64 {
    qty * rate
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_base(
    _: usize,
    _: usize,
    material: f64,
    energy: f64,
    depreciation: f64,
    upkeep: f64,
) -> f64 {
    material + energy + depreciation + upkeep
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_percentage(
    _: usize,
    _: usize,
    cost: f64,
    percent: f64,
) -> f64 {
    cost * percent / 100.
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_sum(
    _: usize,
    _: usize,
    a: f64,
    b: f64,
    c: f64,
) -> f64 {
    a + b + c
}
#[no_mangle]
pub extern "system" fn Java_it_price3d_Pricing_difference(
    _: usize,
    _: usize,
    a: f64,
    b: f64,
) -> f64 {
    a - b
}
