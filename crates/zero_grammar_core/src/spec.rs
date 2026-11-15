//! Frozen vocabulary contract.
//!
//! The id table below is the single source of truth shared by the tokenizer, the ONNX
//! exporter, the Rust decoder and the mobile bindings. Changing an id is a breaking
//! artifact change and requires an ADR.

/// Total vocabulary size, including control tokens and emoji.
pub const VOCAB_SIZE: u32 = 16_384;

/// Number of reserved control slots. Sized at 64 so new task tokens never force a
/// vocabulary migration again; 31 are in use.
pub const CONTROL_SLOT_COUNT: usize = 64;

/// First emoji id. Emoji occupy `[64, 184)`.
pub const EMOJI_FIRST_ID: u32 = 64;

/// Number of canonical, single-token emoji.
pub const EMOJI_COUNT: u32 = 120;

/// First byte-level BPE merge id. Merges occupy `[184, 16384)`.
pub const MERGE_FIRST_ID: u32 = EMOJI_FIRST_ID + EMOJI_COUNT;

/// Number of BPE merges (`16_200`).
pub const MERGE_COUNT: u32 = VOCAB_SIZE - MERGE_FIRST_ID;

/// A named control token and its frozen id.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ControlToken {
    /// Token string as it appears in the tokenizer metadata.
    pub name: &'static str,
    /// Frozen id in the 0..64 control block.
    pub id: u32,
}

const fn ct(name: &'static str, id: u32) -> ControlToken {
    ControlToken { name, id }
}

/// The 64 reserved control slots. Thirty-one are in use; the rest stay reserved.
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
    ct("<VIBE:GENZ>", 25),
    ct("<PHRASE:IDIOM>", 26),
    ct("<PHRASE:PROVERB>", 27),
    ct("<PHRASE:VERB>", 28),
    ct("<PHRASE:COLLOC>", 29),
    ct("<PHRASE:FORMAL>", 30),
    ct("<reserved:31>", 31),
    ct("<reserved:32>", 32),
    ct("<reserved:33>", 33),
    ct("<reserved:34>", 34),
    ct("<reserved:35>", 35),
    ct("<reserved:36>", 36),
    ct("<reserved:37>", 37),
    ct("<reserved:38>", 38),
    ct("<reserved:39>", 39),
    ct("<reserved:40>", 40),
    ct("<reserved:41>", 41),
    ct("<reserved:42>", 42),
    ct("<reserved:43>", 43),
    ct("<reserved:44>", 44),
    ct("<reserved:45>", 45),
    ct("<reserved:46>", 46),
    ct("<reserved:47>", 47),
    ct("<reserved:48>", 48),
    ct("<reserved:49>", 49),
    ct("<reserved:50>", 50),
    ct("<reserved:51>", 51),
    ct("<reserved:52>", 52),
    ct("<reserved:53>", 53),
    ct("<reserved:54>", 54),
    ct("<reserved:55>", 55),
    ct("<reserved:56>", 56),
    ct("<reserved:57>", 57),
    ct("<reserved:58>", 58),
    ct("<reserved:59>", 59),
    ct("<reserved:60>", 60),
    ct("<reserved:61>", 61),
    ct("<reserved:62>", 62),
    ct("<reserved:63>", 63),
];

/// Why a vocabulary table is invalid.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SpecError {
    /// The table does not contain the declared number of slots.
    WrongSlotCount,
    /// Ids are not the contiguous range `0..CONTROL_SLOT_COUNT` in order.
    NonContiguousIds,
    /// An id falls outside the vocabulary.
    IdOutOfRange,
    /// Two tokens share a name.
    DuplicateName,
    /// Emoji and merge ranges do not partition the control-free space.
    RangeMismatch,
}

impl core::fmt::Display for SpecError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        let msg = match self {
            Self::WrongSlotCount => "control table size does not match CONTROL_SLOT_COUNT",
            Self::NonContiguousIds => "control ids must be the contiguous range 0..64",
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
    fn exactly_sixty_four_slots() {
        assert_eq!(CONTROL_TOKENS.len(), 64);
        assert_eq!(CONTROL_SLOT_COUNT, 64);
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
            "<VIBE:GENZ>",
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
            "<PHRASE:IDIOM>",
            "<PHRASE:PROVERB>",
            "<PHRASE:VERB>",
            "<PHRASE:COLLOC>",
            "<PHRASE:FORMAL>",
        ];
        assert_eq!(required.len(), 26, "26 of 64 slots must be in use");
        for name in required {
            assert!(control_id(name).is_some(), "missing {name}");
        }
    }

    #[test]
    fn ranges_partition_the_vocabulary() {
        assert_eq!(EMOJI_FIRST_ID, 64);
        assert_eq!(MERGE_FIRST_ID, 184);
        assert_eq!(MERGE_COUNT, 16_200);
        assert_eq!(
            CONTROL_SLOT_COUNT as u32 + EMOJI_COUNT + MERGE_COUNT,
            VOCAB_SIZE
        );
        assert!(is_control(0) && is_control(63) && !is_control(64));
        assert!(is_emoji(64) && is_emoji(183) && !is_emoji(184));
        assert!(is_merge(184) && is_merge(16_383) && !is_merge(16_384));
    }

    #[test]
    fn remaining_slots_are_reserved() {
        let used = 31;
        let reserved = CONTROL_TOKENS[used..]
            .iter()
            .filter(|token| token.name.starts_with("<reserved:"))
            .count();
        assert_eq!(reserved, CONTROL_SLOT_COUNT - used);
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
