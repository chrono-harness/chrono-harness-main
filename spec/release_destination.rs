use vstd::prelude::*;

verus! {

/// Classify one decoded tag-catalog state. Zero omits the row.
#[no_mangle]
pub extern "C" fn tag_catalog_destination(state: u8) -> (destination: u8)
    ensures
        destination == 1 <==> state == 1,
        destination == 2 <==> state == 2,
        destination == 0 <==> state != 1 && state != 2,
{
    match state {
        1 => 1,
        2 => 2,
        _ => 0,
    }
}

}
