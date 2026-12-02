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

pub const LOWER_A: u8 = 97;
pub const LOWER_Z: u8 = 122;
pub const DIGIT_0: u8 = 48;
pub const DIGIT_9: u8 = 57;
pub const HYPHEN: u8 = 45;
pub const SLASH: u8 = 47;
pub const DOT: u8 = 46;
pub const UNDERSCORE: u8 = 95;

// A prefix can be empty (0), inside the product (1), immediately after
// the slash (2), inside the capability (3), or already invalid (4).
pub open spec fn id_alnum(b: u8) -> bool {
    (LOWER_A <= b <= LOWER_Z) || (DIGIT_0 <= b <= DIGIT_9)
}

/// Each transition consumes exactly one byte. Only a capability prefix is a
/// complete SPEC ID. A second slash and every non-ASCII byte are rejected.
#[no_mangle]
pub extern "C" fn spec_id_step(prefix: u8, b: u8) -> (next: u8)
    ensures
        next <= 4,
        next != 0,
        (next == 1) <==> (prefix == 0 && id_alnum(b)
            || prefix == 1 && (id_alnum(b) || b == HYPHEN)),
        (next == 2) <==> (prefix == 1 && b == SLASH),
        (next == 3) <==> (prefix == 2 && id_alnum(b)
            || prefix == 3 && (id_alnum(b) || b == HYPHEN || b == DOT || b == UNDERSCORE)),
{
    let alnum = (LOWER_A <= b && b <= LOWER_Z) || (DIGIT_0 <= b && b <= DIGIT_9);
    match prefix {
        0 if alnum => 1,
        1 if alnum || b == HYPHEN => 1,
        1 if b == SLASH => 2,
        2 if alnum => 3,
        3 if alnum || b == HYPHEN || b == DOT || b == UNDERSCORE => 3,
        _ => 4,
    }
}

}
