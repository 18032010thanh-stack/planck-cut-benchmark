# GPU rendering / Render bằng GPU

Rendering in this repo is headless Chrome (`project/tools/capture.mjs`) drawing a three.js page,
writing JPEG frames, then ffmpeg. Everything below is about which machine runs that Chrome.

---

## Tiếng Việt

### 1. Tóm tắt

- Mặc định: `render` chạy trên `ubuntu-latest` (GitHub-hosted) với `SOFTWARE_GL=1`,
  tức là Chrome vẽ bằng SwiftShader (phần mềm, dùng CPU). Không có GPU.
- Muốn dùng GPU: chọn input `runner = self-hosted-gpu` và tự gắn một máy runner có GPU thật.
- Không có GPU runner thì cứ để `hosted-cpu`. Workflow vẫn chạy y như hôm nay.

### 2. Runner GitHub-hosted có GPU không?

**Không.** `ubuntu-latest`, `windows-latest`, `macos-latest` (và các runner nhỏ hơn của GitHub)
không có GPU rời. Cách duy nhất để có GPU trên Actions là:

1. self-hosted runner gắn với máy có GPU, hoặc
2. larger runner / GPU runner do tổ chức tự đặt riêng (phải được cấp và phải trả tiền; repo này không giả định là có).

Repo này không tuyên bố có sẵn GPU. Nếu bạn chưa dựng runner GPU thì coi như không có.

### 3. Chọn input nào

| Workflow | Input | Chạy trên | GL |
| --- | --- | --- | --- |
| `render.yml` | `runner = hosted-cpu` (mặc định) | `ubuntu-latest` | `SOFTWARE_GL=1` → `--use-angle=swiftshader` |
| `render.yml` | `runner = self-hosted-gpu` | runner có label `self-hosted`, `linux`, `x64`, `gpu` | `SOFTWARE_GL` rỗng → không ép SwiftShader, Chrome dùng GL thật |
| `render-gpu.yml` | — (không hỏi) | như trên, luôn `self-hosted-gpu` | như trên |

`render-gpu.yml` chỉ là vỏ gọi lại `render.yml` (`uses: ./.github/workflows/render.yml`),
nên hai workflow không thể lệch nhau. Cùng mode, cùng step, cùng tên artifact.

### 4. Gắn self-hosted GPU runner

**Label (bắt buộc đủ cả 4):** `self-hosted`, `linux`, `x64`, `gpu`.
Nếu thiếu một label, job sẽ nằm chờ ("Waiting for a runner to pick up this job") chứ không báo lỗi.

**Cài runner:**

```bash
# Settings → Actions → Runners → New self-hosted runner (Linux x64), rồi trên máy GPU:
mkdir actions-runner && cd actions-runner
curl -o actions-runner.tar.gz -L <URL_runner_tar_gz_GitHub_đưa_ra>
tar xzf actions-runner.tar.gz
./config.sh --url https://github.com/<owner>/<repo> --token <TOKEN> --labels self-hosted,linux,x64,gpu --unattended
./svc.sh install && ./svc.sh start   # chạy như service; hoặc ./run.sh để chạy tay
```

**Driver + phụ thuộc Chrome (Ubuntu/Debian):**

```bash
# 1) Driver NVIDIA (bản LTS ổn định; máy ảo cần bật GPU passthrough)
sudo apt-get install -y nvidia-driver-550
sudo reboot
nvidia-smi            # phải liệt kê được GPU

# 2) Thư viện Chrome cần (headless=new vẫn cần các lib này)
sudo apt-get install -y ffmpeg fonts-dejavu-core \
  libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libgbm1 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libx11-xcb1 libxcursor1 libxi6 \
  libxtst6 libasound2t64 libpango-1.0-0 libcairo2 libxss1
```

- User chạy runner phải có quyền đọc `/dev/nvidia*` (thường chỉ cần thuộc group `video`/`render`).
- Workflow vẫn cài Chrome bằng `browser-actions/setup-chrome`; máy GPU không cần Chrome sẵn.
- Trên nhánh `self-hosted-gpu`, bước "System deps" **không** chạy `sudo apt-get` hàng loạt nữa:
  nó chỉ cài `ffmpeg` nếu thiếu và chỉ khi `sudo` không hỏi mật khẩu, còn lại chỉ cảnh báo.
  Runner GPU nên được chuẩn bị trước như trên.

### 5. Kiểm tra có dùng GPU thật không

Step **GPU check** (chỉ chạy với `self-hosted-gpu`) in ra `nvidia-smi` và tên WebGL renderer
(`WEBGL_debug_renderer_info`). Nếu renderer là `SwiftShader` / `llvmpipe` / `softpipe`, step **fail**
vì như vậy là vẫn render bằng CPU. Thông tin này là bằng chứng duy nhất đáng tin; đừng suy ra từ việc
"máy có card đồ họa".

### 6. Vì sao nhanh hơn (chỉ số đo được)

Baseline CPU đã đo trên `ubuntu-latest` + SwiftShader, khung 1080×1920:

- khoảng **5–6 giây/khung**
- khoảng **2,5 giờ cho 1650 khung** (bộ phim đầy đủ)
- `timeout-minutes: 330` của job là để chứa được mức này

Chưa có số đo trên GPU trong repo này, nên tài liệu **không** đưa ra con số tốc độ GPU nào.
Lý do về mặt cơ chế: SwiftShader dựng hình bằng CPU, còn GPU dựng hình bằng phần cứng chuyên dụng,
nên phần dựng hình có thể nhanh hơn nhiều — nhưng mức nhanh thực tế phụ thuộc card, driver và cả
phần không phải dựng hình (chụp ảnh, mã hoá JPEG, ffmpeg). Muốn biết thì chạy `mode = preview` trên
runner GPU và so với baseline ở trên.

### 7. Nếu chưa có GPU runner

Ở lại `hosted-cpu`. Đó là đường mặc định, đã được giữ nguyên: `ubuntu-latest`, `SOFTWARE_GL=1`,
`timeout-minutes: 330`, cùng thứ tự step, cùng tên step, cùng tên artifact `render-<mode>-<run_number>`.
Đừng chọn `self-hosted-gpu` khi chưa có runner: job sẽ treo ở trạng thái chờ và không render gì cả.

### 8. Giới hạn đã biết (đọc từ `project/tools/capture.mjs`, file này không được sửa)

- `capture.mjs` bật SwiftShader bằng `...(process.env.SOFTWARE_GL ? ['--use-angle=swiftshader'] : [])`.
  Vì chuỗi `"0"` vẫn là "truthy", nên **`SOFTWARE_GL=0` không tắt được SwiftShader** — phải để biến
  này **rỗng**. Workflow làm đúng như vậy.
- Không có cờ env riêng kiểu `GPU=1`: đường GL thật chỉ là "đừng đặt `SOFTWARE_GL`".
- `capture.mjs` luôn truyền `--ignore-gpu-blocklist` và `--enable-unsafe-swiftshader`.
  Cờ thứ hai chỉ là fallback của Chrome khi không có GL; nó không tự ép SwiftShader.
- Biến `CHROME=/đường/dẫn/chrome` **có** được hỗ trợ (dùng trước danh sách đường dẫn mặc định).
  Bước GPU check export biến này khi `setup-chrome` cài Chrome ở chỗ khác `/usr/bin/google-chrome`.
- Mỗi khung là một lần `Runtime.evaluate` tuần tự qua DevTools; không có song song hoá trong script.

---

## English

### 1. Summary

- Default: `render` runs on GitHub-hosted `ubuntu-latest` with `SOFTWARE_GL=1`, i.e. Chrome draws
  through SwiftShader (software, on the CPU). No GPU involved.
- To use a GPU: pick the `runner = self-hosted-gpu` input and attach your own GPU machine as a runner.
- No GPU runner? Stay on `hosted-cpu`. The workflow then behaves exactly as it does today.

### 2. Do GitHub-hosted runners have a GPU?

**No.** `ubuntu-latest`, `windows-latest`, `macos-latest` and the smaller GitHub runner sizes have no
discrete GPU. GPU on Actions means either a self-hosted runner on a GPU machine, or a larger/GPU
runner provisioned for the organisation (which has to be granted and paid for; this repo assumes
neither). Nothing here claims a GPU is available — if you have not built a GPU runner, you do not have one.

### 3. Which input to pick

| Workflow | Input | Runs on | GL |
| --- | --- | --- | --- |
| `render.yml` | `runner = hosted-cpu` (default) | `ubuntu-latest` | `SOFTWARE_GL=1` → `--use-angle=swiftshader` |
| `render.yml` | `runner = self-hosted-gpu` | runner labelled `self-hosted`, `linux`, `x64`, `gpu` | `SOFTWARE_GL` empty → no forced SwiftShader, Chrome uses real GL |
| `render-gpu.yml` | — (not asked) | as above, always `self-hosted-gpu` | as above |

`render-gpu.yml` is only a wrapper that calls `render.yml` (`uses: ./.github/workflows/render.yml`),
so the two cannot drift: same modes, same steps, same artifact name.

### 4. Attaching a self-hosted GPU runner

**Labels (all four are required):** `self-hosted`, `linux`, `x64`, `gpu`. If one is missing the job
just sits in "Waiting for a runner to pick up this job" — it does not fail loudly.

**Install the runner:**

```bash
# Settings → Actions → Runners → New self-hosted runner (Linux x64), then on the GPU machine:
mkdir actions-runner && cd actions-runner
curl -o actions-runner.tar.gz -L <runner tar.gz URL from GitHub>
tar xzf actions-runner.tar.gz
./config.sh --url https://github.com/<owner>/<repo> --token <TOKEN> --labels self-hosted,linux,x64,gpu --unattended
./svc.sh install && ./svc.sh start   # as a service, or ./run.sh to run it by hand
```

**Driver + Chrome dependencies (Ubuntu/Debian):**

```bash
# 1) NVIDIA driver (an LTS branch; VMs need GPU passthrough enabled)
sudo apt-get install -y nvidia-driver-550
sudo reboot
nvidia-smi            # must list the GPU

# 2) Libraries headless Chrome needs (--headless=new still needs them)
sudo apt-get install -y ffmpeg fonts-dejavu-core \
  libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libgbm1 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libx11-xcb1 libxcursor1 libxi6 \
  libxtst6 libasound2t64 libpango-1.0-0 libcairo2 libxss1
```

- The user the runner service runs as must be able to open `/dev/nvidia*` (usually via the
  `video`/`render` groups).
- The workflow still installs Chrome with `browser-actions/setup-chrome`; the GPU machine does not
  need a pre-installed Chrome.
- On the `self-hosted-gpu` branch the "System deps" step no longer runs a broad `sudo apt-get`: it
  installs `ffmpeg` only if it is missing and only when `sudo` is passwordless, and otherwise just
  warns. Provision the GPU runner up front as shown above.

### 5. Checking that the GPU is really used

The **GPU check** step (only on `self-hosted-gpu`) prints `nvidia-smi` and the WebGL renderer name
(`WEBGL_debug_renderer_info`). If the renderer reports `SwiftShader`, `llvmpipe` or `softpipe`, the
step **fails**, because that means the render is still on the CPU. That probe is the only trustworthy
evidence — do not infer it from "the machine has a graphics card".

### 6. Why it can be faster (measured CPU numbers only)

Measured CPU baseline on `ubuntu-latest` with SwiftShader, 1080×1920 frames:

- about **5–6 seconds per frame**
- about **2.5 hours for 1650 frames** (the full film)
- the job's `timeout-minutes: 330` exists to fit that

There is no GPU measurement in this repo, so this document quotes **no** GPU speed-up figure.
Mechanically, SwiftShader rasterises on the CPU while a GPU rasterises in dedicated hardware, so the
drawing part can be much faster — but the real gain depends on the card, the driver, and the parts
that are not drawing (frame readback, JPEG encoding, ffmpeg). To find out, run `mode = preview` on
the GPU runner and compare against the baseline above.

### 7. If you have no GPU runner

Stay on `hosted-cpu`. That is the default path and it is unchanged: `ubuntu-latest`, `SOFTWARE_GL=1`,
`timeout-minutes: 330`, same step order, same step names, same artifact name
`render-<mode>-<run_number>`. Do not select `self-hosted-gpu` before the runner exists: the job will
simply queue and render nothing.

### 8. Known limitations (read from `project/tools/capture.mjs`, which must not be edited)

- `capture.mjs` enables SwiftShader via `...(process.env.SOFTWARE_GL ? ['--use-angle=swiftshader'] : [])`.
  The string `"0"` is still truthy, so **`SOFTWARE_GL=0` does not disable SwiftShader** — the variable
  has to be **empty**. The workflow does exactly that.
- There is no dedicated env switch such as `GPU=1`: the real-GL path is simply "do not set `SOFTWARE_GL`".
- `capture.mjs` always passes `--ignore-gpu-blocklist` and `--enable-unsafe-swiftshader`. The second is
  only Chrome's fallback when no GL is available; it does not force SwiftShader.
- The `CHROME=/path/to/chrome` variable **is** supported (it is checked before the default paths). The
  GPU check step exports it when `setup-chrome` installs Chrome somewhere other than `/usr/bin/google-chrome`.
- Each frame is a sequential DevTools `Runtime.evaluate`; the script has no parallelism.
