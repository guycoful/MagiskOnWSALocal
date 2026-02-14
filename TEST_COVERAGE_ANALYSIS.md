# Test Coverage Analysis

## Current State

**Test coverage: 0%.** The codebase has no unit tests, no integration tests, no test
configurations, and no test directories. The only automated quality check is ShellCheck
linting for shell scripts via GitHub Actions.

---

## Testable Components and Recommendations

### 1. `Prop` Class (High Priority)

**Files:** `scripts/fixGappsProp.py:26`, `scripts/extractMagisk.py:28`, `scripts/generateWSALinks.py:35`

The `Prop` class (an `OrderedDict` subclass for Android property files) appears in three
separate copies across the codebase. It is pure logic with no I/O dependencies, making it
the easiest and highest-value target for unit tests.

**What to test:**
- Parsing key=value lines correctly
- Preserving non-property lines (comments, blank lines) with `.N` keys
- Handling values that contain `=` characters (the `split('=', 1)` behavior)
- Round-trip fidelity: `str(Prop(file))` should reproduce the original content
- The `__iadd__` operator for appending comment lines
- The `__str__` serialization format

**Additional note:** The three copies should ideally be consolidated into a shared module,
which would also make testing simpler.

---

### 2. `fixGappsProp.py` — Property Patching Logic (High Priority)

**File:** `scripts/fixGappsProp.py`

The `fix_prop`, `description`, and `fingerprint` functions contain critical logic for
modifying Android build properties so that Google Play Services works correctly.

**What to test:**
- `description()` formats the string correctly given known property values
- `fingerprint()` formats the string correctly given known property values
- `fix_prop()` applies all expected property modifications:
  - Brand, manufacturer, product, device, model, flavor are set
  - Build description and fingerprint are computed and written
  - The comment marker `# extra prop added by MagiskOnWSA` is injected
- `fix_prop()` is a no-op when the file doesn't exist

**How to test:** Create a sample `build.prop` as a fixture (string or temp file), run
`fix_prop` against it, and assert the resulting properties match expectations.

---

### 3. `extractWSA.py` — Archive Extraction Logic (Medium Priority)

**File:** `scripts/extractWSA.py`

**What to test:**
- Architecture-based filtering: given a zip with multiple entries, only the correct arch
  is selected
- Version string parsing from filenames (`zip_name.split("_")` logic at lines 63-68)
- Language/scale resource pack detection (the `'language' in` / `'scale' in` checks)
- Resource renaming logic (`resources.pri` -> `resources.{name}.pri`)

**How to test:** Create in-memory zip files using `zipfile.ZipFile` with `io.BytesIO`,
populate them with mock entries, and verify the extraction behavior. The version parsing
logic can be tested as a pure function if extracted.

---

### 4. `extractMagisk.py` — Magisk APK Extraction (Medium Priority)

**File:** `scripts/extractMagisk.py`

**What to test:**
- `abi_map` correctly maps `x64`/`arm64` to Android ABI names
- `extract_as` renames files correctly during extraction
- The standalone policy detection (`zip.getinfo` try/except at line 69)
- Comment parsing via `Prop` for version info extraction

**How to test:** Build a mock zip with the expected `lib/x86_64/libmagisk*.so` structure
and verify correct files are extracted to expected paths.

---

### 5. `generateMagiskLink.py` — Download Link Generation (Medium Priority)

**File:** `scripts/generateMagiskLink.py`

**What to test:**
- Correct API URL construction for each release type (stable, beta, canary, debug)
- Fallback behavior: when the primary GitHub URL fails, the jsdelivr fallback is used
- Output file format: the aria2 download list format (`url\n  dir=...\n  out=...\n`)
- Edge case: empty `magisk_ver` defaults to `"stable"`

**How to test:** Mock `requests.get` to return controlled JSON responses and verify the
output file content.

---

### 6. `generateGappsLink.py` — GApps Link Generation (Medium Priority)

**File:** `scripts/generateGappsLink.py`

**What to test:**
- OpenGApps API response parsing and link extraction
- OpenGApps SourceForge RSS fallback with regex matching
- MindTheGapps SourceForge RSS parsing
- MindTheGapps GitHub API fallback with rate-limit handling
- `abi_map` and `android_api_map` lookups
- Correct aria2 output format

**How to test:** Mock `requests.get` for each code path with representative responses.

---

### 7. `generateKernelSULink.py` — KernelSU Link Generation (Medium Priority)

**File:** `scripts/generateKernelSULink.py`

**What to test:**
- Asset matching regex for arch and kernel version
- Behavior when no matching asset is found (should exit with code 1)
- GitHub API rate-limit handling (403 response)
- Environment file writing

**How to test:** Mock `requests.get` with sample GitHub release API responses.

---

### 8. `generateWSALinks.py` — WSA Download Link Generation (Lower Priority)

**File:** `scripts/generateWSALinks.py`

This script talks to Microsoft's update API using SOAP/XML. It is the most complex script
and hardest to unit test due to heavy coupling to external APIs.

**What to test:**
- XML response parsing for filenames and update identities
- Regex-based filename matching for architecture filtering (lines 144-163)
- Version extraction from filenames
- Thread-based download request dispatching

**How to test:** Capture real XML responses as fixtures and test the parsing/matching logic
against them. The threaded download logic can be tested by mocking the session.

---

### 9. `getWSAMainVersion.py` — Version Extraction (Low Priority, Easy Win)

**File:** `scripts/getWSAMainVersion.py`

A small script that extracts the main version number from a WSA zip filename.

**What to test:**
- Version string parsing from zip entry filenames
- Architecture filtering within the zip

**How to test:** Create a minimal zip with a correctly-named entry and verify the parsed
version.

---

### 10. `build.sh` — Main Build Script (Lower Priority)

**File:** `scripts/build.sh` (~920 lines)

This is the core orchestration script. Full integration testing is impractical without the
actual WSA images and tools, but specific functions within it can be validated.

**What to test with ShellCheck + BATS or similar:**
- Argument parsing and validation logic
- Environment variable setup
- Error handling paths (e.g., missing dependencies)
- The `--help` output

---

### 11. `install_deps.sh` — Dependency Installation (Lower Priority)

**File:** `scripts/install_deps.sh`

**What to test:**
- Package manager detection logic
- Correct package names for each distribution
- Missing binary detection

---

## Recommended Testing Infrastructure

1. **Framework:** `pytest` — it is already the Python community standard and requires
   minimal setup.

2. **Directory structure:**
   ```
   tests/
   ├── conftest.py              # shared fixtures (sample prop files, mock zips)
   ├── test_prop.py             # Prop class unit tests
   ├── test_fix_gapps_prop.py   # fixGappsProp logic tests
   ├── test_extract_wsa.py      # extractWSA parsing/filtering tests
   ├── test_extract_magisk.py   # extractMagisk extraction tests
   ├── test_generate_magisk_link.py
   ├── test_generate_gapps_link.py
   ├── test_generate_kernelsu_link.py
   └── test_generate_wsa_links.py
   ```

3. **Refactoring needed:** The scripts currently read `sys.argv` at module level and
   execute logic on import. To make them testable, the core logic should be wrapped in
   functions (e.g., `def main():`) with a `if __name__ == "__main__":` guard. The `Prop`
   class should be extracted into a shared `prop.py` module.

4. **CI integration:** Add a `pytest` step to the existing GitHub Actions workflow,
   running before the build step.

---

## Priority Order

| Priority | Component | Effort | Value |
|----------|-----------|--------|-------|
| 1 | `Prop` class unit tests | Low | High — catches parsing regressions in core data structure |
| 2 | `fixGappsProp` logic tests | Low | High — incorrect props break Google Play |
| 3 | `extractWSA` version parsing | Low | Medium — version misparse breaks the build |
| 4 | `extractMagisk` extraction | Medium | Medium — wrong binaries = broken root |
| 5 | `generate*Link` scripts | Medium | Medium — catches API/format changes |
| 6 | `generateWSALinks` XML parsing | High | Medium — complex but critical |
| 7 | `build.sh` argument validation | Medium | Low — ShellCheck already covers syntax |

Starting with items 1-3 would cover the most critical pure-logic paths with minimal effort
and no external dependencies.
