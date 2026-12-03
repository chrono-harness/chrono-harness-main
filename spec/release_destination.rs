use vstd::prelude::*;

verus! {

pub open spec fn adapter_text(kind: u8) -> Seq<char> {
    match kind {
        0 => include_str!("catalog.py")@,
        1 => include_str!("prepare_release.py")@,
        2 => include_str!("query.py")@,
        3 => include_str!("releases.py")@,
        4 => include_str!("test_query.py")@,
        5 => include_str!("test_releases.py")@,
        _ => ""@,
    }
}

/// Callers compare the deployed adapter with the UTF-8 source seen by the
/// verified compiler. A negative result marks the end of its input.
#[no_mangle]
pub extern "C" fn spec_adapter_byte(kind: u8, index: usize) -> (value: i16)
    ensures ({
        let bytes = vstd::utf8::encode_utf8(adapter_text(kind));
        if index < bytes.len() { value == bytes[index as int] as int } else { value == -1 }
    }),
{
    let source = match kind {
        0 => include_str!("catalog.py"),
        1 => include_str!("prepare_release.py"),
        2 => include_str!("query.py"),
        3 => include_str!("releases.py"),
        4 => include_str!("test_query.py"),
        5 => include_str!("test_releases.py"),
        _ => "",
    };
    let bytes = source.as_bytes();
    if index < bytes.len() { bytes[index] as i16 } else { -1 }
}

/// A managed consumer must present the candidate from its producer's plan.
/// The standalone installation can prepare a dirty local checkout.
#[no_mangle]
pub extern "C" fn spec_producer_candidate(managed: u8, fixed: u8, same: u8) -> (ok: u8)
    ensures ok <= 1, ok == 1 <==> managed == 0 || (managed == 1 && fixed == 1 && same == 1),
{
    if managed == 0 || (managed == 1 && fixed == 1 && same == 1) { 1 } else { 0 }
}

/// Publish the staged receipt only for the original inputs, declarations,
/// adapter sources and Git revision that the compiler and replay consumed.
#[no_mangle]
pub extern "C" fn spec_publish_receipt(inputs: u8, registration: u8, sources: u8, head: u8) -> (ok: u8)
    ensures ok <= 1, ok == 1 <==> inputs == 1 && registration == 1 && sources == 1 && head == 1,
{
    if inputs == 1 && registration == 1 && sources == 1 && head == 1 { 1 } else { 0 }
}

/// The graph replay has two independently specified public CLI fixtures:
/// a defined capability and a malformed identifier. Both have to call the
/// installed program. Forwarding the same output through the fallback fails.
#[no_mangle]
pub extern "C" fn spec_expected_lookup(valid: u8, status: u8, output_matches: u8, called: u8) -> (accepted: u8)
    ensures accepted <= 1, accepted == 1 <==> output_matches == 1 && called == 1
        && (valid == 1 && status == 0 || valid == 0 && status == 2),
{
    if output_matches == 1 && called == 1 && (valid == 1 && status == 0 || valid == 0 && status == 2) { 1 } else { 0 }
}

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

/// For a published tag without a catalog, only its matching historical
/// declaration supplies changes. A disagreement with the tag commit is an error.
#[no_mangle]
pub extern "C" fn spec_historical_source(historical: u8, same_commit: u8) -> (outcome: u8)
    ensures
        outcome == 0 <==> historical != 1,
        outcome == 1 <==> historical == 1 && same_commit == 1,
        outcome == 2 <==> historical == 1 && same_commit != 1,
{
    if historical != 1 { 0 } else if same_commit == 1 { 1 } else { 2 }
}

/// Classify one release in the reverse query after restricting the rows to
/// the requested requirement. An invalid immutable catalog stays unverified.
#[no_mangle]
pub extern "C" fn spec_version_destination(invalid: u8, change: u8, plan: u8, declared: u8) -> (outcome: u8)
    ensures
        outcome == 2 <==> invalid == 1,
        outcome == 1 <==> invalid != 1 && (change == 1 || plan == 1 || declared == 1),
        outcome == 0 <==> invalid != 1 && change != 1 && plan != 1 && declared != 1,
{
    if invalid == 1 { 2 } else if change == 1 || plan == 1 || declared == 1 { 1 } else { 0 }
}

/// Independent expected exit and native returns for the fixed replay cases:
/// tag catalog, reverse history, and a direct history source disagreement.
/// -1 pads positions that the caller never observed.
#[no_mangle]
pub extern "C" fn spec_test_release_replay(
    case: u8, exit: i32, calls: usize, first: i16, second: i16, third: i16,
) -> (accepted: u8)
    ensures
        accepted <= 1,
        (accepted == 1) <==> (
            case == 1 && exit == 0 && calls == 1 && first == 1 && second == -1 && third == -1
            || case == 2 && exit == 0 && calls == 3 && first == 1 && second == 1 && third == 0
            || case == 3 && exit == 2 && calls == 1 && first == 2 && second == -1 && third == -1
        ),
{
    let matches = match (case, exit, calls, first, second, third) {
        (1, 0, 1, 1, -1, -1) => true,
        (2, 0, 3, 1, 1, 0) => true,
        (3, 2, 1, 2, -1, -1) => true,
        _ => false,
    };
    if matches { 1 } else { 0 }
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

/// A positive rank names a vertex emitted by the topological sorter. Zero
/// means the vertex could not be emitted. A missing target is reported first.
#[no_mangle]
pub extern "C" fn spec_graph_edge(known: u8, source: u64, target: u64) -> (status: u8)
    ensures
        status == 0 <==> known == 1 && 0 < target < source,
        status == 1 <==> known != 1,
        status == 2 <==> known == 1 && (source == 0 || target == 0),
        status == 3 <==> known == 1 && source > 0 && target >= source,
{
    if known != 1 { 1 }
    else if source == 0 || target == 0 { 2 }
    else if target >= source { 3 }
    else { 0 }
}

/// In prerequisite-first order, a dependency affects this node exactly when it
/// is the queried vertex itself or one of its immediate prerequisites is affected.
#[no_mangle]
pub extern "C" fn spec_impact_member(root: u8, reached_prerequisite: u8) -> (selected: u8)
    ensures selected <= 1, selected == 1 <==> root == 1 || reached_prerequisite == 1,
{
    if root == 1 || reached_prerequisite == 1 { 1 } else { 0 }
}

pub open spec fn ranked_reached(edges: Seq<Set<int>>, marks: Seq<bool>, root: int) -> bool {
    marks.len() <= edges.len() && forall|i: int| 0 <= i < marks.len() ==>
        #[trigger] marks[i] == (i == root || exists|p: int| 0 <= p < i && edges[i].contains(p) && marks[p])
}

/// An impacted vertex is the root or has an impacted prerequisite. Appending
/// this outcome keeps the reachability relation true for the whole ordered
/// prefix. Strict predecessor ranks make the recurrence unique.
pub proof fn ranked_impact_step(edges: Seq<Set<int>>, marks: Seq<bool>, root: int, selected: bool)
    requires ranked_reached(edges, marks, root), marks.len() < edges.len(),
        selected == (marks.len() == root || exists|p: int| 0 <= p < marks.len()
            && edges[marks.len() as int].contains(p) && marks[p]),
    ensures ranked_reached(edges, marks.push(selected), root),
{
    let next = marks.push(selected);
    assert forall|i: int| 0 <= i < next.len() implies
        #[trigger] next[i] == (i == root || exists|p: int| 0 <= p < i && edges[i].contains(p) && next[p]) by {
        assert forall|p: int| 0 <= p < i implies next[p] == marks[p] by {}
        if i < marks.len() {
            assert(marks[i] == (i == root || exists|p: int| 0 <= p < i && edges[i].contains(p) && marks[p]));
        }
    }
}

/// The live query accepts only schema 2. Immutable release catalogs may
/// explicitly select schema 1 or both versions. Other JSON values encode as 0.
#[no_mangle]
pub extern "C" fn spec_catalog_schema(version: u8, accepted: u8) -> (ok: u8)
    ensures ok <= 1,
        (ok == 1) <==> (version == 1 && (accepted == 1 || accepted == 3)
            || version == 2 && (accepted == 2 || accepted == 3)),
{
    if (version == 1 && (accepted == 1 || accepted == 3))
        || (version == 2 && (accepted == 2 || accepted == 3)) { 1 } else { 0 }
}

/// Validate the decoded top-level fields before indexing any requirement.
#[no_mangle]
pub extern "C" fn spec_catalog_header(fields: u8, repository: u8, rows: u8) -> (error: u8)
    ensures
        error == 0 <==> fields == 1 && repository == 1 && rows == 1,
        error == 1 <==> fields != 1,
        error == 2 <==> fields == 1 && (repository != 1 || rows != 1),
{
    if fields != 1 { 1 } else if repository != 1 || rows != 1 { 2 } else { 0 }
}

/// A normalized schema-2 contract encodes the observations of the JSON
/// decoder, the string grammar and the URL parser. Preserve diagnostic order.
#[no_mangle]
pub extern "C" fn spec_contract_error(capability: u8, positional: u8, fields: u8,
    behavior: u8, details: u8, criteria: u8, evidence: u8) -> (error: u8)
    ensures
        error <= 5,
        error == 1 <==> capability != 1 || positional != 0,
        error == 2 <==> capability == 1 && positional == 0 && fields != 1,
        error == 3 <==> capability == 1 && positional == 0 && fields == 1
            && (behavior != 1 || details > 1),
        error == 4 <==> capability == 1 && positional == 0 && fields == 1
            && behavior == 1 && details <= 1 && criteria != 1,
        error == 5 <==> capability == 1 && positional == 0 && fields == 1
            && behavior == 1 && details <= 1 && criteria == 1 && evidence != 1,
        error == 0 <==> capability == 1 && positional == 0 && fields == 1
            && behavior == 1 && details <= 1 && criteria == 1 && evidence == 1,
{
    if capability != 1 || positional != 0 { 1 }
    else if fields != 1 { 2 }
    else if behavior != 1 || details > 1 { 3 }
    else if criteria != 1 { 4 }
    else if evidence != 1 { 5 }
    else { 0 }
}

/// Choose the first row error before indexing. The caller supplies facts from
/// the decoded JSON value, validated ID, current index and Unicode string.
#[no_mangle]
pub extern "C" fn spec_requirement_error(object: u8, valid_id: u8, owned: u8,
    duplicate: u8, title: u8) -> (error: u8)
    ensures
        error == 1 <==> object != 1,
        error == 2 <==> object == 1 && valid_id != 1,
        error == 3 <==> object == 1 && valid_id == 1 && owned != 1,
        error == 4 <==> object == 1 && valid_id == 1 && owned == 1 && duplicate != 0,
        error == 5 <==> object == 1 && valid_id == 1 && owned == 1 && duplicate == 0 && title != 1,
        error == 0 <==> object == 1 && valid_id == 1 && owned == 1 && duplicate == 0 && title == 1,
{
    if object != 1 { 1 }
    else if valid_id != 1 { 2 }
    else if owned != 1 { 3 }
    else if duplicate != 0 { 4 }
    else if title != 1 { 5 }
    else { 0 }
}

/// Validate the decoded dependency list, preserving the original first error.
#[no_mangle]
pub extern "C" fn spec_requires_error(array: u8, valid_ids: u8, distinct: u8) -> (error: u8)
    ensures
        error == 1 <==> array != 1,
        error == 2 <==> array == 1 && valid_ids != 1,
        error == 3 <==> array == 1 && valid_ids == 1 && distinct != 1,
        error == 0 <==> array == 1 && valid_ids == 1 && distinct == 1,
{
    if array != 1 { 1 } else if valid_ids != 1 { 2 } else if distinct != 1 { 3 } else { 0 }
}

/// In the reported dependency direction, ranks fall strictly along every
/// accepted edge. A nonempty path of accepted edges cannot return to its start.
pub proof fn accepted_path_has_distinct_ends(ranks: Seq<u64>)
    requires
        ranks.len() >= 2,
        forall|i: int| 0 <= i < ranks.len() - 1 ==> ranks[i + 1] < #[trigger] ranks[i],
    ensures ranks.last() < ranks.first(),
    decreases ranks.len(),
{
    if ranks.len() > 2 {
        let tail = ranks.drop_first();
        assert forall|i: int| 0 <= i < tail.len() - 1 implies tail[i + 1] < #[trigger] tail[i] by {
            assert(ranks[(i + 1) + 1] < ranks[i + 1]);
        }
        accepted_path_has_distinct_ends(tail);
        assert(tail.last() == ranks.last());
    }
    assert(ranks[1] < ranks[0]);
}

}
