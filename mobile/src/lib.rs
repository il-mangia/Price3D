#[path = "../../desktop/src/document.rs"]
mod document;
#[path = "../../desktop/src/model.rs"]
mod model;

use jni::{
    objects::{JByteArray, JClass},
    sys::jbyteArray,
    JNIEnv,
};
use model::{money, Doc, Photo, LABELS};

fn run(action: i32, input: &[u8]) -> Result<Vec<u8>, String> {
    match action {
        0 => Ok(Doc::default().encode()),
        1 => Ok(Doc::decode(input)?.encode()),
        2 => Ok(Photo::new(input)?.png),
        3..=5 => {
            let doc = Doc::decode(input)?;
            let q = doc.quote()?;
            if action == 5 {
                return Ok([
                    money(q.sale),
                    if q.discount > 0. {
                        money(-q.discount)
                    } else {
                        String::new()
                    },
                    money(q.total),
                ]
                .join("\n")
                .into_bytes());
            }
            if action == 4 {
                return Ok(doc.export(&q).into_bytes());
            }
            let mut rows = vec![
                money(q.total),
                format!("{:.1} g   ·   {:.2} h", q.weight, q.time).replace('.', ","),
            ];
            for (name, value) in LABELS.into_iter().zip(q.costs).chain([
                ("Costi vivi", q.live),
                ("Costo completo", q.cost),
                ("Ricarico", q.markup),
                ("Prezzo di vendita", q.sale),
                ("Sconto", q.discount),
                ("Guadagno", q.gain),
            ]) {
                rows.push(format!("{name}    {}", money(value)));
            }
            if q.total > 0. {
                rows.push(format!("Margine    {:.1}%", q.gain / q.total * 100.).replace('.', ","));
            }
            Ok(rows.join("\n").into_bytes())
        }
        _ => Err("Operazione sconosciuta".into()),
    }
}

// Byte arrays preserve both UTF-8 project fields and the binary PNG suffix.
#[no_mangle]
pub extern "system" fn Java_it_price3d_Core_run(
    mut env: JNIEnv,
    _: JClass,
    action: i32,
    data: JByteArray,
) -> jbyteArray {
    let result = env
        .convert_byte_array(&data)
        .map_err(|e| e.to_string())
        .and_then(|input| run(action, &input))
        .and_then(|output| {
            env.byte_array_from_slice(&output)
                .map_err(|e| e.to_string())
        });
    match result {
        Ok(bytes) => bytes.into_raw(),
        Err(message) => {
            let _ = env.throw_new("java/lang/IllegalArgumentException", message);
            std::ptr::null_mut()
        }
    }
}
