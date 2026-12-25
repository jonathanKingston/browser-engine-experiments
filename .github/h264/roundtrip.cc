// Encodes frames with the H.264 adapter of the shim and decodes them again.
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <condition_variable>
#include <chrono>
#include <vector>
#include "api/environment/environment_factory.h"
#include "api/video/i420_buffer.h"
#include "api/video/builtin_video_bitrate_allocator_factory.h"
#include "api/video_codecs/video_encoder.h"
#include "api/video_codecs/video_decoder.h"
#include "api/video_codecs/video_codec.h"
#include "modules/video_coding/include/video_error_codes.h"
#include "api/video_codecs/video_encoder_factory_template_open_h264_adapter.h"
#include "api/video_codecs/video_decoder_factory_template_open_h264_adapter.h"
#if defined(WEBRTC_MAC)
#include "videotoolbox.h"
using E = VideoToolboxEncoderTemplateAdapter; using D = VideoToolboxDecoderTemplateAdapter;
#else
using E = webrtc::OpenH264EncoderTemplateAdapter; using D = webrtc::OpenH264DecoderTemplateAdapter;
#endif
using namespace webrtc;
std::mutex m; std::condition_variable cv; std::vector<EncodedImage> images; int decoded = 0; double worst = 0; int wrong_size = 0; int W, H;
int luma(int i, int x, int y) { return 40 + (x * 100 / W + y * 60 / H + i * 3) % 170; }
struct Sink : EncodedImageCallback {
  Result OnEncodedImage(const EncodedImage& image, const CodecSpecificInfo*) override {
    std::lock_guard l(m); images.push_back(image); cv.notify_all(); return Result(Result::OK); }
  void OnFrameDropped(uint32_t, int, bool) override {} };
struct Out : DecodedImageCallback {
  int32_t Decoded(VideoFrame& f) override {
    auto b = f.video_frame_buffer()->ToI420(); int i = f.rtp_timestamp() / 3000 - 1; double sum = 0;
    if (b->width() != W || b->height() != H) wrong_size++;
    else { for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) sum += std::abs(b->DataY()[y * b->StrideY() + x] - luma(i, x, y)); }
    std::lock_guard l(m); worst = std::max(worst, sum / (W * H)); decoded++; cv.notify_all(); return 0; } };
int main(int argc, char** argv) {
  W = argc > 1 ? atoi(argv[1]) : 640; H = argc > 2 ? atoi(argv[2]) : 360; const int N = 30;
  auto env = CreateEnvironment();
  for (auto& f : E::SupportedFormats()) printf("encode %s\n", f.ToString().c_str());
  for (auto& f : D::SupportedFormats()) printf("decode %s\n", f.ToString().c_str());
  if (E::SupportedFormats().empty()) { puts("no formats"); return D::SupportedFormats().empty() ? 0 : 1; }
  int failures = 0;
  for (auto& format : E::SupportedFormats()) {
    images.clear(); decoded = 0; worst = 0; wrong_size = 0;
    auto encoder = E::CreateEncoder(env, format);
    std::unique_ptr<VideoDecoder> decoder;
    
#if defined(WEBRTC_MAC)
    decoder = D::CreateDecoder(env, format);
#else
    decoder = D::CreateDecoder(format);
#endif

    VideoCodec c; c.codecType = kVideoCodecH264; c.width = W; c.height = H; c.maxFramerate = 30; c.startBitrate = c.maxBitrate = 2000; c.minBitrate = 100; c.qpMax = 51; c.mode = VideoCodecMode::kRealtimeVideo;
    *c.H264() = VideoEncoder::GetDefaultH264Settings(); c.simulcastStream[0].active = true; c.SetScalabilityMode(ScalabilityMode::kL1T1);
    Sink sink; Out out;
    encoder->RegisterEncodeCompleteCallback(&sink);
    int e = encoder->InitEncode(&c, VideoEncoder::Settings(VideoEncoder::Capabilities(false), 4, 1200));
    VideoBitrateAllocation a; a.SetBitrate(0, 0, 2000000); encoder->SetRates({a, 30.0});
    VideoDecoder::Settings s; s.set_codec_type(kVideoCodecH264); s.set_max_render_resolution({W, H}); s.set_number_of_cores(4);
    bool configured = decoder && decoder->Configure(s); if (decoder) decoder->RegisterDecodeCompleteCallback(&out);
    int sent = 0, de = 0;
    for (int i = 0; i < N && !e && configured; i++) {
      auto b = I420Buffer::Create(W, H);
      for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) b->MutableDataY()[y * b->StrideY() + x] = luma(i, x, y);
      memset(b->MutableDataU(), 128, b->StrideU() * b->ChromaHeight()); memset(b->MutableDataV(), 128, b->StrideV() * b->ChromaHeight());
      std::vector<VideoFrameType> t{i ? VideoFrameType::kVideoFrameDelta : VideoFrameType::kVideoFrameKey};
      auto frame = VideoFrame::Builder().set_video_frame_buffer(b).set_rtp_timestamp((i + 1) * 3000).set_timestamp_ms(i * 33 + 1).build();
      size_t before; { std::lock_guard l(m); before = images.size(); }
      if (encoder->Encode(frame, &t)) { printf("encode error at %d\n", i); break; }
      std::unique_lock l(m);
      if (!cv.wait_for(l, std::chrono::milliseconds(300), [&] { return images.size() > before; })) continue;
      auto image = images.back(); l.unlock(); sent++; de |= decoder->Decode(image, 0, i * 33);
    }
    { std::unique_lock l(m); cv.wait_for(l, std::chrono::seconds(3), [&] { return decoded == sent; }); }
    bool ok = !e && configured && sent > N / 2 && decoded == sent && !wrong_size && worst < 12;
    printf("%s %s: init %d, configured %d, encoder %s, decoder %s, encoded %d, decoded %d, decode error %d, wrong size %d, worst mean difference %.2f\n", ok ? "PASS" : "FAIL", format.ToString().c_str(), e, configured,
      encoder->GetEncoderInfo().implementation_name.c_str(), decoder ? decoder->GetDecoderInfo().implementation_name.c_str() : "none", sent, decoded, de, wrong_size, worst);
    failures += !ok; encoder->Release(); if (decoder) decoder->Release();
  }
  return failures != 0;
}
