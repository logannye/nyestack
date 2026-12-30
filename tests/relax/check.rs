use relax::{relax, Update};

#[test]
fn compare_widened() {
    let samples = [
        None,
        Some(0),
        Some(1),
        Some(2),
        Some(1 << 31),
        Some(u32::MAX - 1),
        Some(u32::MAX),
    ];
    for pending in [true, false] {
        for old in samples {
            for source in samples {
                for edge in samples {
                    let sum = source.zip(edge).map(|(x, y)| u64::from(x) + u64::from(y));
                    let expected = match (pending, sum) {
                        (true, Some(n)) if n > u64::from(u32::MAX) => Update::Overflow,
                        (true, Some(n)) => {
                            Update::Value(Some(old.unwrap_or(u32::MAX).min(n as u32)))
                        }
                        _ => Update::Value(old),
                    };
                    match (relax(pending, old, source, edge), expected) {
                        (Update::Value(actual), Update::Value(want)) => assert_eq!(actual, want),
                        (Update::Overflow, Update::Overflow) => (),
                        _ => panic!("wrong branch"),
                    }
                }
            }
        }
    }
}
