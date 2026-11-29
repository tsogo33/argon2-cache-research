# Evidence trail for the references

For every reference in the paper: what kind of source it is, which claim in the
paper it supports, and where in the source that claim can be checked. Short quotes
are given in quotation marks; everything else is a paraphrase. All sources were
opened and checked between 25 and 29 November 2026.

| # | Source | Type |
|---|---|---|
| 1 | Biryukov, Dinu, Khovratovich, Josefsson, *RFC 9106*, IRTF, Sep. 2021 | Standard (IRTF/CFRG, Informational RFC) |
| 2 | Biryukov, Dinu, Khovratovich, *Argon2: New Generation of Memory-Hard Functions…*, IEEE EuroS&P 2016, pp. 292–302 | Peer-reviewed conference paper |
| 3 | Password Hashing Competition website | Official competition website |
| 4 | OWASP *Password Storage Cheat Sheet* | Community guidance (website) |
| 5 | AMD *Ryzen 7 5800H Drivers and Downloads* page, Specifications section | Manufacturer specification |
| 6 | Drepper, *Memory part 2: CPU caches*, LWN.net, 1 Oct 2007 | Technical article (not peer-reviewed) |
| 7 | Microsoft Learn, *Energy saver* (Jun 2024) | Vendor documentation |
| 8 | Choi, Soma, Pedram, IEEE TCAD vol. 24 no. 1, pp. 18–28, Jan 2005 | Peer-reviewed journal article |
| 9 | argon2-cffi 25.1.0 API reference (author Hynek Schlawack) | Software documentation |
| 10 | Microsoft Learn, *PowerRegisterForEffectivePowerModeNotifications* | Vendor API documentation |
| 11 | Microsoft Learn, *EFFECTIVE_POWER_MODE enumeration* | Vendor API documentation |
| 12 | Windows SDK 10.0.26100.0, header `um/powersetting.h` | Vendor software (header file) |

## Claim by claim

**[1] RFC 9106**
- Argon2id must be supported: Section 1, "Argon2id MUST be supported by any implementation".
- Memory is made of 1024-byte blocks: Section 3.2, step 2.
- The compression function is based on BLAKE2b: Sections 3.5 and 3.6.
- Argon2 "exploits the cache and memory organization" of recent Intel and AMD CPUs: Section 1.
- Its design raises the cost of dedicated hardware: Section 3.6 (multiplications increase the running time of ASIC implementations).
- In passes after the first, the old block is XORed with the new one: Section 3.2, step 6 (Figure 6).
- The reference block position uses the mapping J1 → |W|(1 − J1²/2⁶⁴): Section 3.4.2 (Figure 12). The paper's reading that this favours *recent* blocks is marked as a hypothesis, because the RFC does not say so directly.
- The "second recommended option" is t = 3, **p = 4**, 64 MiB: Section 4, item 2.
- Implementers should choose t by timing Argon2 on their machine: Section 4, step 10 ("Figure out the maximum t such that the running time does not exceed…").

**[2] Argon2 paper (EuroS&P 2016)**
- Argon2 resists dedicated hardware, is "exceptionally fast on regular PC", and fills memory "in 0.6 cycles per byte": abstract on IEEE Xplore (document 7467361). Page numbers are from Crossref.

**[3] Password Hashing Competition**
- Argon2 was selected as the winner: home page ("selected one winner, Argon2").

**[4] OWASP Password Storage Cheat Sheet**
- Minimum Argon2id settings: 19 MiB, t = 2, p = 1; alternative 12 MiB, t = 3, p = 1: section on Argon2id.

**[5] AMD Ryzen 7 5800H page**
- 8 cores, 3.2 GHz base, up to 4.4 GHz boost, L2 4 MB, L3 16 MB, Zen 3: Specifications section.
- "512 KiB per core" is calculated by us: 4 MB ÷ 8 cores.

**[6] Drepper (LWN)**
- About 14 cycles for an L2 access and about 240 cycles for main memory: table of access times (numbers Intel gives for a Pentium M). The paper says "on an older Intel processor".

**[7] Microsoft, Energy saver**
- Energy saver can be set to run while the device is plugged in: the page says users can configure Windows Settings to "always run energy saver" when plugged in.
- The page describes reduced energy use but gives no exact performance limits (used in the Discussion).

**[8] Choi, Soma, Pedram (IEEE TCAD 2005)**
- Their frequency-scaling method uses "the ratio of the total off-chip access time to the total on-chip computation time": abstract on IEEE Xplore (document 1372658).
- For memory-bound programs: more than 70% CPU energy saving with a 12% performance loss, on an XScale embedded platform: same abstract.

**[9] argon2-cffi documentation**
- `argon2.low_level.hash_secret_raw` and its parameters: API reference. The memory cost is in kibibytes (see `PasswordHasher` / `Parameters.memory_cost`).

**[10]–[12] Microsoft power-mode API**
- `PowerRegisterForEffectivePowerModeNotifications` registers a callback that reports the effective power mode: [10].
- The `EFFECTIVE_POWER_MODE` members, including the aliases `EnergySaverHighSavings` = `BatterySaver` and `EnergySaverStandard` = `BetterBattery`: [11].
- Numeric values (BatterySaver 0, BetterBattery 1, Balanced 2, HighPerformance 3, MaxPerformance 4, …): order of the enum in the SDK header [12].

## Literature search note

Searches on 29 November 2026 for earlier measurements of Argon2's cost across CPU
cache sizes found no such study. The Argon2 specification document
(password-hashing.net/argon2-specs.pdf) could not be read as text and is therefore
not cited.
