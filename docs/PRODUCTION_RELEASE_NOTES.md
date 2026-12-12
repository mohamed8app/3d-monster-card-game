# Production Release Notes & Deferred Tasks

## 1. Asset Protection & Binary Hardening (Pre-Launch / Production Only)
*Status: Deferred until approaching production release (do not enable during active art/video iteration).*

### Goals
Prevent casual extraction or direct viewing of game card artwork, environment textures, and environment loop videos (`.jpg`, `.png`, `.mp4`) in shipped builds (`StandaloneWindows64` / `Android`), while keeping raw project assets unencrypted inside the Unity source repository for fast iteration.

### Recommended Implementation Architecture (~98–99% Protection)
1. **Scripting Backend -> `IL2CPP`:**
   - Switch Unity Player Settings from `Mono` to **`IL2CPP`** (with `Managed Stripping Level` enabled) so C# decryption logic and key derivation compile to native C++ machine code instead of easily decompilable `.NET` IL (`Assembly-CSharp.dll`).
2. **Build-Time Asset Encryption Pipeline (Post-Process / Build Script):**
   - Keep raw assets in `UnityGame/Assets/` untouched during development.
   - During production build packaging, encrypt `StreamingAssets` textures/cards into a binary archive or per-file encrypted blobs (`.dat` / `.pak` with AES-256 / ChaCha20 + custom magic header, no plaintext `.jpg`/`.png`/`.mp4` left in build output).
   - Derive/obfuscate the decryption key in native code rather than storing a plain ASCII string constant.
3. **In-Memory Image Decryption:**
   - Decrypt texture/card bytes strictly in RAM and upload directly via `Texture2D.LoadImage(decryptedBytes)` (never write decrypted images to disk).
4. **In-Memory Video Playback (`VideoPlayer`):**
   - Avoid writing decrypted `.mp4` files to temporary disk directories.
   - Use either **AES-encrypted AssetBundles (`AssetBundle.LoadFromMemory` / custom `Stream`)** containing `VideoClip` assets, OR an **in-process local loopback `HttpListener` (`127.0.0.1` with per-session auth token + HTTP Range support)** that streams decrypted bytes on the fly from memory directly to `VideoPlayer`.
5. **Android/Mobile Parity Check:**
   - Before shipping mobile builds, ensure `BattlefieldAtmosphereEngine.KnownMobileVideoStems` includes all 10 finalized elements (`fire`, `light`, `water`, `ice`, `dark`, `desert`, `air`, `electric`, `forest`, `earth`).
