# WebGL 2 3D textures

Servo was missing most of the calls that fill 3D and 2D array textures. Eight pending patches add them. Of the 389 Khronos WebGL pages that these calls blocked, 347 now pass, up from none. No page was lost.

These results stay out of the WPT score, the priority counts and the dashboard.

## Results

The pages come from the WebGL tests in Servo's own tree at the pin, and ran with the runner from `claude/explore-extra-suites`. Both builds were Linux release builds of `dropwdframepaint` (1290) with software rendering. Every page has a result in every run.

| Patch | Pages passing, of 389 | Gained | Lost |
|---|---:|---:|---:|
| `dropwdframepaint` | 0 | | |
| `teximage3dcheck` | 0 | 0 | 0 |
| `mipmapsizes` | 0 | 0 | 0 |
| `texsubimage3d` | 2 | 2 | 0 |
| `teximage3dsource` | 344 | 342 | 0 |
| `teximage3doffset` | 344 | 0 | 0 |
| `copytexsubimage3d` | 345 | 1 | 0 |
| `teximage3dbuffer` | 346 | 1 | 0 |
| `compressedteximage3d` | 347 | 1 | 0 |

The patches with no gain fix checks or pass more assertions on pages that still fail. For example, `teximage3doffset` takes `views-with-offsets` from 115 passing assertions to 161.

All 2,099 WebGL pages outside `deqp` went from 1,567 passing to 1,919. Besides the 347, four pages gained because the calls now exist. Two more had crashed in the first run and pass on both builds when repeated.

One page, `two-unreferenced-varyings`, crashed in the second run. An earlier run of the patches crashed on `dependent-buffer-change` instead. Both passed all eight repeats on each build, so neither loss is counted.

A page of 267 checks covers zero, negative, huge and overflowing sizes and offsets, unpack layouts, pixel buffers, image sources, copies, mipmaps and S3TC. All pass. Another 36 checks confirm that cross-origin images and canvases throw, with and without a 3D texture bound.

## The crash that `teximage3dcheck` fixes

On the unpatched pin, any page that can use WebGL 2 can crash Servo with one `texImage3D` call. This one passes a 1 KB array for a texture that needs about 4.3 GB:

```js
gl.bindTexture(gl.TEXTURE_3D, gl.createTexture());
gl.texImage3D(gl.TEXTURE_3D, 0, gl.R11F_G11F_B10F, 1222, 1979, 148, 0, gl.RGB, gl.FLOAT, new Float32Array(256));
```

The expected size, 12 × 1222 × 1979 × 148 bytes, wraps in 32 bits to 992. The array passes the size check, the driver reads past its end, and the WebGL thread segfaults. That was the result in both runs. A depth of 147 doesn't wrap and is refused with `INVALID_OPERATION`.

With `teximage3dcheck`, both depths are refused and nothing crashes. A read that stayed inside mapped memory could in principle copy other data from the process into a texture. That has not been tried.

## What still fails

| Pages | Cause |
|---:|---|
| 34 | SVG images can't be uploaded to WebGL at all. The matching 2D pages fail too. |
| 3 | The 2D uploads lack a source offset or part of the pixel buffer layout: `views-with-offsets`, `tex-image-and-sub-image-with-array-buffer-view-sub-source` and `tex-unpack-params`. |
| 1 | `tex-input-validation` expects different errors from `copyTexImage2D` and, for two bad formats, from `texImage3D`. |
| 1 | `tex-mipmap-levels`: `generateMipmap` ignores `TEXTURE_BASE_LEVEL` and accepts formats that can't be filtered. |
| 1 | `tex-new-formats`: a 2D upload accepts the wrong data type for a sized format. |
| 1 | `read-draw-when-missing-image`: reading a color buffer that has no image is not an error. |
| 1 | `copy-texture-image-luma-format`: alpha and luminance textures sample as black in WebGL 2. 2D textures do the same without these patches. |

SVG upload is the next change worth making, since it blocks the same pages in 2D and 3D.

## Limits

- `compressedTexImage3D` and `compressedTexSubImage3D` don't read pixel buffers.
- `copyTexSubImage3D` doesn't refuse a multisampled read framebuffer, because Servo doesn't record the sample count.
- The results come from builds on stage 1290. The patches also apply after stage 1299, but have not been built there.
- The size check for 2D uploads still uses 32-bit arithmetic. It may crash in the same way as `texImage3D` did, but that has not been tested.
