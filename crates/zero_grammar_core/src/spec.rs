//! Frozen vocabulary contract.
//!
//! The id table below is the single source of truth shared by the tokenizer, the ONNX
//! exporter, the Rust decoder and the mobile bindings. Changing an id is a breaking
//! artifact change and requires an ADR.

/// Total vocabulary size, including control tokens and emoji.
pub const VOCAB_SIZE: u32 = 16_384;

/// Number of reserved control slots. Sized at 128 for headroom; 52 are in use.
pub const CONTROL_SLOT_COUNT: usize = 128;

/// First emoji id. Emoji occupy `[128, 248)`.
pub const EMOJI_FIRST_ID: u32 = 128;

/// Number of canonical, single-token emoji.
pub const EMOJI_COUNT: u32 = 120;

/// First byte-level BPE merge id. Merges occupy `[248, 16384)`.
pub const MERGE_FIRST_ID: u32 = EMOJI_FIRST_ID + EMOJI_COUNT;

/// Number of BPE merges (`16_136`).
pub const MERGE_COUNT: u32 = VOCAB_SIZE - MERGE_FIRST_ID;

/// A named control token and its frozen id.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ControlToken {
    /// Token string as it appears in the tokenizer metadata.
    pub name: &'static str,
    /// Frozen id in the 0..128 control block.
    pub id: u32,
}

const fn ct(name: &'static str, id: u32) -> ControlToken {
    ControlToken { name, id }
}

/// The 128 reserved control slots. Fifty-two are in use; the rest stay reserved.
pub const CONTROL_TOKENS: [ControlToken; CONTROL_SLOT_COUNT] = [
    // 0..4 structural
    ct("<pad>", 0),
    ct("<bos>", 1),
    ct("<eos>", 2),
    ct("<unk>", 3),
    ct("<sep>", 4),
    // 5..6 tasks
    ct("<FIX>", 5),
    ct("<LEARN>", 6),
    // 7..13 register vibes
    ct("<VIBE:PRO>", 7),
    ct("<VIBE:ELEGANT>", 8),
    ct("<VIBE:EMOTIONAL>", 9),
    ct("<VIBE:FUNNY>", 10),
    ct("<VIBE:ENERGETIC>", 11),
    ct("<VIBE:CASUAL>", 12),
    ct("<VIBE:GENZ>", 13),
    // 14..16 tense
    ct("<TENSE:PRESENT>", 14),
    ct("<TENSE:PAST>", 15),
    ct("<TENSE:FUTURE>", 16),
    // 17..20 deliberation
    ct("<THINK:1>", 17),
    ct("<THINK:2>", 18),
    ct("<THINK:3>", 19),
    ct("<THINK:4>", 20),
    // 21..25 toggles
    ct("<EMOJI:ON>", 21),
    ct("<EMOJI:OFF>", 22),
    ct("<FULLFORM:OFF>", 23),
    ct("<FULLFORM:SMART>", 24),
    ct("<FULLFORM:ALWAYS>", 25),
    // 26..30 phrase types
    ct("<PHRASE:IDIOM>", 26),
    ct("<PHRASE:PROVERB>", 27),
    ct("<PHRASE:VERB>", 28),
    ct("<PHRASE:COLLOC>", 29),
    ct("<PHRASE:FORMAL>", 30),
    // 31..49 status tones (19)
    ct("<TONE:HAPPY>", 31),
    ct("<TONE:WEGOTTHIS>", 32),
    ct("<TONE:EXHAUSTED>", 33),
    ct("<TONE:LOWMOOD>", 34),
    ct("<TONE:THINKING>", 35),
    ct("<TONE:HARDWORKING>", 36),
    ct("<TONE:STUDYING>", 37),
    ct("<TONE:BUSY>", 38),
    ct("<TONE:DND>", 39),
    ct("<TONE:FUN>", 40),
    ct("<TONE:CHECKIN>", 41),
    ct("<TONE:WORKOUT>", 42),
    ct("<TONE:COFFEE>", 43),
    ct("<TONE:PARENT>", 44),
    ct("<TONE:MEDITATING>", 45),
    ct("<TONE:CHILL>", 46),
    ct("<TONE:SLEEPING>", 47),
    ct("<TONE:GAMING>", 48),
    ct("<TONE:MUSIC>", 49),
    // 50 adult tone
    ct("<TONE:NAUGHTY>", 50),
    // 51 eighth register
    ct("<VIBE:ISLAMIC>", 51),
    // 52..127 reserved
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
    ct("<reserved:64>", 64),
    ct("<reserved:65>", 65),
    ct("<reserved:66>", 66),
    ct("<reserved:67>", 67),
    ct("<reserved:68>", 68),
    ct("<reserved:69>", 69),
    ct("<reserved:70>", 70),
    ct("<reserved:71>", 71),
    ct("<reserved:72>", 72),
    ct("<reserved:73>", 73),
    ct("<reserved:74>", 74),
    ct("<reserved:75>", 75),
    ct("<reserved:76>", 76),
    ct("<reserved:77>", 77),
    ct("<reserved:78>", 78),
    ct("<reserved:79>", 79),
    ct("<reserved:80>", 80),
    ct("<reserved:81>", 81),
    ct("<reserved:82>", 82),
    ct("<reserved:83>", 83),
    ct("<reserved:84>", 84),
    ct("<reserved:85>", 85),
    ct("<reserved:86>", 86),
    ct("<reserved:87>", 87),
    ct("<reserved:88>", 88),
    ct("<reserved:89>", 89),
    ct("<reserved:90>", 90),
    ct("<reserved:91>", 91),
    ct("<reserved:92>", 92),
    ct("<reserved:93>", 93),
    ct("<reserved:94>", 94),
    ct("<reserved:95>", 95),
    ct("<reserved:96>", 96),
    ct("<reserved:97>", 97),
    ct("<reserved:98>", 98),
    ct("<reserved:99>", 99),
    ct("<reserved:100>", 100),
    ct("<reserved:101>", 101),
    ct("<reserved:102>", 102),
    ct("<reserved:103>", 103),
    ct("<reserved:104>", 104),
    ct("<reserved:105>", 105),
    ct("<reserved:106>", 106),
    ct("<reserved:107>", 107),
    ct("<reserved:108>", 108),
    ct("<reserved:109>", 109),
    ct("<reserved:110>", 110),
    ct("<reserved:111>", 111),
    ct("<reserved:112>", 112),
    ct("<reserved:113>", 113),
    ct("<reserved:114>", 114),
    ct("<reserved:115>", 115),
    ct("<reserved:116>", 116),
    ct("<reserved:117>", 117),
    ct("<reserved:118>", 118),
    ct("<reserved:119>", 119),
    ct("<reserved:120>", 120),
    ct("<reserved:121>", 121),
    ct("<reserved:122>", 122),
    ct("<reserved:123>", 123),
    ct("<reserved:124>", 124),
    ct("<reserved:125>", 125),
    ct("<reserved:126>", 126),
    ct("<reserved:127>", 127),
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
            Self::NonContiguousIds => "control ids must be the contiguous range 0..128",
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
    fn exactly_one_hundred_twenty_eight_slots() {
        assert_eq!(CONTROL_TOKENS.len(), 128);
        assert_eq!(CONTROL_SLOT_COUNT, 128);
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
    fn twenty_tones_exist() {
        let tones = [
            "HAPPY",
            "WEGOTTHIS",
            "EXHAUSTED",
            "LOWMOOD",
            "THINKING",
            "HARDWORKING",
            "STUDYING",
            "BUSY",
            "DND",
            "FUN",
            "CHECKIN",
            "WORKOUT",
            "COFFEE",
            "PARENT",
            "MEDITATING",
            "CHILL",
            "SLEEPING",
            "GAMING",
            "MUSIC",
            "NAUGHTY",
        ];
        assert_eq!(tones.len(), 20, "the catalog is pruned to 20 tones");
        for tone in tones {
            let name = format!("<TONE:{tone}>");
            assert!(control_id(&name).is_some(), "missing {name}");
        }
    }

    #[test]
    fn removed_tones_are_gone() {
        for gone in [
            "<TONE:MILKTEA>",
            "<TONE:EATING>",
            "<TONE:SELFIE>",
            "<TONE:BROKEN>",
            "<TONE:ZONING>",
            "<TONE:MYSTERIOUS>",
            "<TONE:BOT>",
            "<TONE:WORKTRIP>",
            "<TONE:RUSHING>",
            "<TONE:SAVIOR>",
            "<TONE:FIGHTING>",
            "<TONE:LUCK>",
            "<TONE:ENERGETIC>",
            "<TONE:SLACKIN>",
            "<TONE:CAT>",
            "<TONE:DOG>",
        ] {
            assert!(
                control_id(gone).is_none(),
                "{gone} should have been removed"
            );
        }
    }

    #[test]
    fn eight_register_vibes_exist() {
        let vibes = [
            "<VIBE:PRO>",
            "<VIBE:ELEGANT>",
            "<VIBE:EMOTIONAL>",
            "<VIBE:FUNNY>",
            "<VIBE:ENERGETIC>",
            "<VIBE:CASUAL>",
            "<VIBE:GENZ>",
            "<VIBE:ISLAMIC>",
        ];
        assert_eq!(vibes.len(), 8);
        for vibe in vibes {
            assert!(control_id(vibe).is_some(), "missing {vibe}");
        }
    }

    #[test]
    fn core_task_tokens_exist() {
        let required = [
            "<FIX>",
            "<LEARN>",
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
        assert_eq!(required.len(), 19);
        for name in required {
            assert!(control_id(name).is_some(), "missing {name}");
        }
    }

    #[test]
    fn ranges_partition_the_vocabulary() {
        assert_eq!(EMOJI_FIRST_ID, 128);
        assert_eq!(MERGE_FIRST_ID, 248);
        assert_eq!(MERGE_COUNT, 16_136);
        assert_eq!(
            CONTROL_SLOT_COUNT as u32 + EMOJI_COUNT + MERGE_COUNT,
            VOCAB_SIZE
        );
        assert!(is_control(0) && is_control(127) && !is_control(128));
        assert!(is_emoji(128) && is_emoji(247) && !is_emoji(248));
        assert!(is_merge(248) && is_merge(16_383) && !is_merge(16_384));
    }

    #[test]
    fn remaining_slots_are_reserved() {
        let used = 52;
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
        assert_eq!(control_name(200), None);
    }
}
