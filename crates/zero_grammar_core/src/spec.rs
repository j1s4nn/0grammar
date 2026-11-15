//! Frozen vocabulary contract.
//!
//! The id table below is the single source of truth shared by the tokenizer, the ONNX
//! exporter, the Rust decoder and the mobile bindings. Changing an id is a breaking
//! artifact change and requires an ADR.

/// Total vocabulary size, including control tokens and emoji.
pub const VOCAB_SIZE: u32 = 16_384;

/// Number of reserved control slots.
pub const CONTROL_SLOT_COUNT: usize = 32;

/// First emoji id. Emoji occupy `[32, 152)`.
pub const EMOJI_FIRST_ID: u32 = 32;

/// Number of canonical, single-token emoji.
pub const EMOJI_COUNT: u32 = 120;

/// First byte-level BPE merge id. Merges occupy `[152, 16384)`.
pub const MERGE_FIRST_ID: u32 = EMOJI_FIRST_ID + EMOJI_COUNT;

/// Number of BPE merges (`16_232`).
pub const MERGE_COUNT: u32 = VOCAB_SIZE - MERGE_FIRST_ID;

/// A named control token and its frozen id.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ControlToken {
    /// Token string as it appears in the tokenizer metadata.
    pub name: &'static str,
    /// Frozen id in the 0..32 control block.
    pub id: u32,
}

const fn ct(name: &'static str, id: u32) -> ControlToken {
    ControlToken { name, id }
}

/// The 32 reserved control slots. Twenty are in use; the rest are reserved so that a
/// future task does not force a vocabulary migration.
pub const CONTROL_TOKENS: [ControlToken; CONTROL_SLOT_COUNT] = [
    ct("<pad>", 0),
    ct("<bos>", 1),
    ct("<eos>", 2),
    ct("<unk>", 3),
    ct("<sep>", 4),
    ct("<FIX>", 5),
    ct("<LEARN>", 6),
    ct("<VIBE:PRO>", 7),
    ct("<VIBE:ELEGANT>", 8),
    ct("<VIBE:EMOTIONAL>", 9),
    ct("<VIBE:FUNNY>", 10),
    ct("<VIBE:ENERGETIC>", 11),
    ct("<VIBE:CASUAL>", 12),
    ct("<TENSE:PRESENT>", 13),
    ct("<TENSE:PAST>", 14),
    ct("<TENSE:FUTURE>", 15),
    ct("<THINK:1>", 16),
    ct("<THINK:2>", 17),
    ct("<THINK:3>", 18),
    ct("<THINK:4>", 19),
    ct("<EMOJI:ON>", 20),
    ct("<EMOJI:OFF>", 21),
    ct("<FULLFORM:OFF>", 22),
    ct("<FULLFORM:SMART>", 23),
    ct("<FULLFORM:ALWAYS>", 24),
    ct("<reserved:25>", 25),
    ct("<reserved:26>", 26),
    ct("<reserved:27>", 27),
    ct("<reserved:28>", 28),
    ct("<reserved:29>", 29),
    ct("<reserved:30>", 30),
    ct("<reserved:31>", 31),
];

/// Why a vocabulary table is invalid.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SpecError {
    /// The table does not have exactly 32 entries.
    WrongSlotCount,
    /// Ids are not the contiguous range 0..32 in order.
    NonContiguousIds,
    /// An id falls outside the vocabulary.
    IdOutOfRange,
    /// Two tokens share a name.
    DuplicateName,
    /// Emoji and merge ranges do not partition the post-control space.
    RangeMismatch,
}

impl core::fmt::Display for SpecError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        let msg = match self {
            Self::WrongSlotCount => "control table must contain exactly 32 entries",
            Self::NonContiguousIds => "control ids must be the contiguous range 0..32",
            Self::IdOutOfRange => "a token id is outside the vocabulary",
            Self::DuplicateName => "duplicate token name",
            Self::RangeMismatch => "emoji and merge ranges do not partition the vocabulary",
        };
        f.write_str(msg)
    }
}

impl std::error::Error for SpecError {}

/// Look up a control token id by exact name.
#[must_use]
pub fn control_id(name: &str) -> Option<u32> {
    CONTROL_TOKENS
        .iter()
        .find(|token| token.name == name)
        .map(|token| token.id)
}

/// Look up a control token name by id.
#[must_use]
pub fn control_name(id: u32) -> Option<&'static str> {
    CONTROL_TOKENS
        .iter()
        .find(|token| token.id == id)
        .map(|token| token.name)
}

/// True when the id belongs to the reserved control block.
#[must_use]
pub const fn is_control(id: u32) -> bool {
    id < CONTROL_SLOT_COUNT as u32
}

/// True when the id belongs to the canonical emoji block.
#[must_use]
pub const fn is_emoji(id: u32) -> bool {
    id >= EMOJI_FIRST_ID && id < MERGE_FIRST_ID
}

/// True when the id belongs to the byte-level BPE merge block.
#[must_use]
pub const fn is_merge(id: u32) -> bool {
    id >= MERGE_FIRST_ID && id < VOCAB_SIZE
}

/// Validate the frozen table. Called by a unit test and by the artifact loader.
pub fn validate() -> Result<(), SpecError> {
    if CONTROL_TOKENS.len() != CONTROL_SLOT_COUNT {
        return Err(SpecError::WrongSlotCount);
    }

    for (expected, token) in CONTROL_TOKENS.iter().enumerate() {
        if token.id != expected as u32 {
            return Err(SpecError::NonContiguousIds);
        }
        if token.id >= VOCAB_SIZE {
            return Err(SpecError::IdOutOfRange);
        }
    }

    let mut seen: Vec<&str> = Vec::with_capacity(CONTROL_SLOT_COUNT);
    for token in &CONTROL_TOKENS {
        if seen.contains(&token.name) {
            return Err(SpecError::DuplicateName);
        }
        seen.push(token.name);
    }

    if EMOJI_FIRST_ID != CONTROL_SLOT_COUNT as u32
        || MERGE_FIRST_ID != EMOJI_FIRST_ID + EMOJI_COUNT
        || MERGE_FIRST_ID + MERGE_COUNT != VOCAB_SIZE
    {
        return Err(SpecError::RangeMismatch);
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn table_is_valid() {
        assert_eq!(validate(), Ok(()));
    }

    #[test]
    fn exactly_thirty_two_slots() {
        assert_eq!(CONTROL_TOKENS.len(), 32);
        assert_eq!(CONTROL_SLOT_COUNT, 32);
    }

    #[test]
    fn ids_are_contiguous_and_sorted() {
        for (index, token) in CONTROL_TOKENS.iter().enumerate() {
            assert_eq!(token.id, index as u32, "id out of order at {index}");
        }
    }

    #[test]
    fn names_are_unique() {
        let mut seen: Vec<&str> = Vec::new();
        for token in &CONTROL_TOKENS {
            assert!(!seen.contains(&token.name), "duplicate {}", token.name);
            seen.push(token.name);
        }
    }

    #[test]
    fn every_required_task_token_exists() {
        let required = [
            "<FIX>",
            "<LEARN>",
            "<VIBE:PRO>",
            "<VIBE:ELEGANT>",
            "<VIBE:EMOTIONAL>",
            "<VIBE:FUNNY>",
            "<VIBE:ENERGETIC>",
            "<VIBE:CASUAL>",
            "<TENSE:PRESENT>",
            "<TENSE:PAST>",
            "<TENSE:FUTURE>",
            "<THINK:1>",
            "<THINK:2>",
            "<THINK:3>",
            "<THINK:4>",
            "<EMOJI:ON>",
            "<EMOJI:OFF>",
            "<FULLFORM:OFF>",
            "<FULLFORM:SMART>",
            "<FULLFORM:ALWAYS>",
        ];
        assert_eq!(required.len(), 20, "20 of 32 slots must be in use");
        for name in required {
            assert!(control_id(name).is_some(), "missing {name}");
        }
    }

    #[test]
    fn ranges_partition_the_vocabulary() {
        assert_eq!(MERGE_FIRST_ID, 152);
        assert_eq!(MERGE_COUNT, 16_232);
        assert_eq!(
            CONTROL_SLOT_COUNT as u32 + EMOJI_COUNT + MERGE_COUNT,
            VOCAB_SIZE
        );
        assert!(is_control(0) && is_control(31) && !is_control(32));
        assert!(is_emoji(32) && is_emoji(151) && !is_emoji(152));
        assert!(is_merge(152) && is_merge(16_383) && !is_merge(16_384));
    }

    #[test]
    fn round_trip_lookup() {
        for token in &CONTROL_TOKENS {
            assert_eq!(control_id(token.name), Some(token.id));
            assert_eq!(control_name(token.id), Some(token.name));
        }
        assert_eq!(control_id("<nope>"), None);
        assert_eq!(control_name(99), None);
    }
}
