#![forbid(unsafe_code)]

pub enum Update {
    Value(Option<u32>),
    Overflow,
}

/// Refine a single pending edge. None denotes infinity, including for the edge.
pub fn relax(pending: bool, old: Option<u32>, source: Option<u32>, edge: Option<u32>) -> Update {
    if !pending {
        return Update::Value(old);
    }
    match (source, edge) {
        (Some(x), Some(y)) => match x.checked_add(y) {
            None => Update::Overflow,
            Some(z) => match old {
                Some(v) if v < z => Update::Value(Some(v)),
                _ => Update::Value(Some(z)),
            },
        },
        _ => Update::Value(old),
    }
}
