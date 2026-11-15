//! 0grammar shared core.
//!
//! One implementation of tokenisation, inference orchestration, memory and platform
//! integration, consumed by the desktop shell, Android and iOS.
//!
//! This crate is currently at the bootstrap stage: the vocabulary contract is frozen and
//! verified here, because every other component depends on it.

#![forbid(unsafe_code)]

pub mod spec;

/// Crate version, surfaced in the app's About panel and in artifact manifests.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
