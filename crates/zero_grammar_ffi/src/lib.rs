//! FFI surface for mobile hosts.
//!
//! The C ABI is intentionally tiny and versioned: hosts call in, never the other way round,
//! and every pointer has a length. Real entry points are added in P4; the version and
//! vocabulary symbols exist now so the build and link path is proven early.
//!
//! FFI is the one place where `unsafe` is permitted, because exporting symbols and handling
//! foreign memory is inherently unsafe. The core crate forbids it entirely.

#![deny(unsafe_op_in_unsafe_fn)]

use zero_grammar_core::spec;

/// ABI version. Hosts must reject a mismatch instead of guessing.
pub const ABI_VERSION: u32 = 1;

/// Return the ABI version. The first symbol any host binds to.
#[unsafe(no_mangle)]
pub extern "C" fn zg_abi_version() -> u32 {
    ABI_VERSION
}

/// Return the vocabulary size the ABI was built against, so a host can detect a mismatch
/// between the shipped tokenizer and the shipped library.
#[unsafe(no_mangle)]
pub extern "C" fn zg_vocab_size() -> u32 {
    spec::VOCAB_SIZE
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn abi_version_is_exposed() {
        assert_eq!(zg_abi_version(), ABI_VERSION);
    }

    #[test]
    fn vocab_size_matches_contract() {
        assert_eq!(zg_vocab_size(), 16_384);
    }
}
