///|
/// Controls how Cairo antialiases rasterized shapes and text.
#derive(Eq, Debug)
pub(all) enum Antialias {
  AntialiasDefault = 0
  AntialiasNone = 1
  AntialiasGray = 2
  AntialiasSubpixel = 3
  AntialiasFast = 4
  AntialiasGood = 5
  AntialiasBest = 6
}

///|
fn antialias_from_raw(raw : Int32) -> Antialias raise CairoError {
  match raw {
    0 => AntialiasDefault
    1 => AntialiasNone
    2 => AntialiasGray
    3 => AntialiasSubpixel
    4 => AntialiasFast
    5 => AntialiasGood
    6 => AntialiasBest
    _ =>
      raise CairoInvalidArgument(
        InvalidStatus,
        "unknown cairo antialias: \{raw}",
      )
  }
}

///|
fn antialias_to_raw(antialias : Antialias) -> Int32 {
  match antialias {
    AntialiasDefault => 0
    AntialiasNone => 1
    AntialiasGray => 2
    AntialiasSubpixel => 3
    AntialiasFast => 4
    AntialiasGood => 5
    AntialiasBest => 6
  }
}

///|
/// Describes which color and alpha channels a surface stores.
#derive(Eq, Debug)
pub(all) enum Content {
  ContentColor = 0x1000
  ContentAlpha = 0x2000
  ContentColorAlpha = 0x3000
}

///|
/// Identifies the backend that owns a Cairo surface.
///
/// Availability of a constructor for a backend depends on the linked Cairo
/// build; this enum can still describe surfaces returned by Cairo.
#derive(Eq, Debug)
pub(all) enum SurfaceType {
  SurfaceTypeImage = 0
  SurfaceTypePdf = 1
  SurfaceTypePs = 2
  SurfaceTypeXlib = 3
  SurfaceTypeXcb = 4
  SurfaceTypeGlitz = 5
  SurfaceTypeQuartz = 6
  SurfaceTypeWin32 = 7
  SurfaceTypeBeos = 8
  SurfaceTypeDirectfb = 9
  SurfaceTypeSvg = 10
  SurfaceTypeOs2 = 11
  SurfaceTypeWin32Printing = 12
  SurfaceTypeQuartzImage = 13
  SurfaceTypeScript = 14
  SurfaceTypeQt = 15
  SurfaceTypeRecording = 16
  SurfaceTypeVg = 17
  SurfaceTypeGl = 18
  SurfaceTypeDrm = 19
  SurfaceTypeTee = 20
  SurfaceTypeXml = 21
  SurfaceTypeSkia = 22
  SurfaceTypeSubsurface = 23
  SurfaceTypeCogl = 24
}

///|
/// Identifies the backend that owns a Cairo device.
#derive(Eq, Debug)
pub(all) enum DeviceType {
  DeviceTypeDrm = 0
  DeviceTypeGl = 1
  DeviceTypeScript = 2
  DeviceTypeXcb = 3
  DeviceTypeXlib = 4
  DeviceTypeXml = 5
  DeviceTypeCogl = 6
  DeviceTypeWin32 = 7
}

///|
/// Selects the winding or even-odd rule used to fill a path.
#derive(Eq, Debug)
pub(all) enum FillRule {
  FillWinding = 0
  FillEvenOdd = 1
}

///|
/// Controls whether font metrics are snapped to the device pixel grid.
#derive(Eq, Debug)
pub(all) enum HintMetrics {
  HintMetricsDefault = 0
  HintMetricsOff = 1
  HintMetricsOn = 2
}

///|
fn hint_metrics_from_raw(raw : Int32) -> HintMetrics raise CairoError {
  match raw {
    0 => HintMetricsDefault
    1 => HintMetricsOff
    2 => HintMetricsOn
    _ =>
      raise CairoInvalidArgument(
        InvalidStatus,
        "unknown cairo hint metrics: \{raw}",
      )
  }
}

///|
fn hint_metrics_to_raw(hint_metrics : HintMetrics) -> Int32 {
  match hint_metrics {
    HintMetricsDefault => 0
    HintMetricsOff => 1
    HintMetricsOn => 2
  }
}

///|
/// Controls whether color glyph data may be rendered.
///
/// Color-mode support requires Cairo 1.18 or newer.
#derive(Eq, Debug)
pub(all) enum ColorMode {
  ColorModeDefault = 0
  ColorModeNoColor = 1
  ColorModeColor = 2
}

///|
fn color_mode_from_raw(raw : Int32) -> ColorMode raise CairoError {
  match raw {
    0 => ColorModeDefault
    1 => ColorModeNoColor
    2 => ColorModeColor
    _ =>
      raise CairoInvalidArgument(
        InvalidStatus,
        "unknown cairo color mode: \{raw}",
      )
  }
}

///|
fn color_mode_to_raw(color_mode : ColorMode) -> Int32 {
  match color_mode {
    ColorModeDefault => 0
    ColorModeNoColor => 1
    ColorModeColor => 2
  }
}

///|
/// Selects the quality/performance tradeoff for pattern dithering.
///
/// Dither state requires Cairo 1.18 or newer.
#derive(Eq, Debug)
pub(all) enum Dither {
  DitherNone = 0
  DitherDefault = 1
  DitherFast = 2
  DitherGood = 3
  DitherBest = 4
}

///|
/// Selects the amount of outline adjustment used when hinting fonts.
#derive(Eq, Debug)
pub(all) enum HintStyle {
  HintStyleDefault = 0
  HintStyleNone = 1
  HintStyleSlight = 2
  HintStyleMedium = 3
  HintStyleFull = 4
}

///|
fn hint_style_from_raw(raw : Int32) -> HintStyle raise CairoError {
  match raw {
    0 => HintStyleDefault
    1 => HintStyleNone
    2 => HintStyleSlight
    3 => HintStyleMedium
    4 => HintStyleFull
    _ =>
      raise CairoInvalidArgument(
        InvalidStatus,
        "unknown cairo hint style: \{raw}",
      )
  }
}

///|
fn hint_style_to_raw(hint_style : HintStyle) -> Int32 {
  match hint_style {
    HintStyleDefault => 0
    HintStyleNone => 1
    HintStyleSlight => 2
    HintStyleMedium => 3
    HintStyleFull => 4
  }
}

///|
/// Describes the physical order of subpixels on a display.
#derive(Eq, Debug)
pub(all) enum SubpixelOrder {
  SubpixelDefault = 0
  SubpixelRgb = 1
  SubpixelBgr = 2
  SubpixelVrgb = 3
  SubpixelVbgr = 4
}

///|
fn subpixel_order_from_raw(raw : Int32) -> SubpixelOrder raise CairoError {
  match raw {
    0 => SubpixelDefault
    1 => SubpixelRgb
    2 => SubpixelBgr
    3 => SubpixelVrgb
    4 => SubpixelVbgr
    _ =>
      raise CairoInvalidArgument(
        InvalidStatus,
        "unknown cairo subpixel order: \{raw}",
      )
  }
}

///|
fn subpixel_order_to_raw(subpixel_order : SubpixelOrder) -> Int32 {
  match subpixel_order {
    SubpixelDefault => 0
    SubpixelRgb => 1
    SubpixelBgr => 2
    SubpixelVrgb => 3
    SubpixelVbgr => 4
  }
}

///|
/// Selects the shape drawn at the end of an open stroked subpath.
#derive(Eq, Debug)
pub(all) enum LineCap {
  LineCapButt = 0
  LineCapRound = 1
  LineCapSquare = 2
}

///|
/// Selects the shape drawn where two stroked path segments meet.
#derive(Eq, Debug)
pub(all) enum LineJoin {
  LineJoinMiter = 0
  LineJoinRound = 1
  LineJoinBevel = 2
}

///|
/// Selects the sampling filter used when reading from a pattern.
#derive(Eq, Debug)
pub(all) enum Filter {
  Fast = 0
  Good = 1
  Best = 2
  Nearest = 3
  Bilinear = 4
  Gaussian = 5
}

///|
/// Selects the Porter-Duff or blend operator used for compositing.
#derive(Eq, Debug)
pub(all) enum Operator {
  OperatorClear = 0
  OperatorSource = 1
  OperatorOver = 2
  OperatorIn = 3
  OperatorOut = 4
  OperatorAtop = 5
  OperatorDest = 6
  OperatorDestOver = 7
  OperatorDestIn = 8
  OperatorDestOut = 9
  OperatorDestAtop = 10
  OperatorXor = 11
  OperatorAdd = 12
  OperatorSaturate = 13
  OperatorMultiply = 14
  OperatorScreen = 15
  OperatorOverlay = 16
  OperatorDarken = 17
  OperatorLighten = 18
  OperatorColorDodge = 19
  OperatorColorBurn = 20
  OperatorHardLight = 21
  OperatorSoftLight = 22
  OperatorDifference = 23
  OperatorExclusion = 24
  OperatorHslHue = 25
  OperatorHslSaturation = 26
  OperatorHslColor = 27
  OperatorHslLuminosity = 28
}

///|
/// Controls how a pattern samples outside its natural bounds.
#derive(Eq, Debug)
pub(all) enum Extend {
  ExtendNone = 0
  Repeat = 1
  Reflect = 2
  Pad = 3
}

///|
/// Selects the slant requested from Cairo's toy font API.
#derive(Eq, Debug)
pub(all) enum FontSlant {
  FontSlantNormal = 0
  FontSlantItalic = 1
  FontSlantOblique = 2
}

///|
/// Selects the weight requested from Cairo's toy font API.
#derive(Eq, Debug)
pub(all) enum FontWeight {
  FontWeightNormal = 0
  FontWeightBold = 1
}

///|
/// A PDF language version supported by a Cairo PDF surface.
#derive(Eq, Debug)
pub(all) enum PDFVersion {
  PdfVersion1_4 = 0
  PdfVersion1_5 = 1
  PdfVersion1_6 = 2
  PdfVersion1_7 = 3
}

///|
/// Identifies the command stored in a copied Cairo path segment.
#derive(Eq, Debug)
pub(all) enum PathDataType {
  PathMoveTo = 0
  PathLineTo = 1
  PathCurveTo = 2
  PathClosePath = 3
}

///|
/// Describes whether a rectangle lies inside, outside, or partly in a region.
#derive(Eq, Debug)
pub(all) enum RegionOverlap {
  RegionOverlapIn = 0
  RegionOverlapOut = 1
  RegionOverlapPart = 2
}

///|
/// Selects a standard metadata field on a Cairo PDF surface.
#derive(Eq, Debug)
pub(all) enum PDFMetadata {
  PdfMetadataTitle = 0
  PdfMetadataAuthor = 1
  PdfMetadataSubject = 2
  PdfMetadataKeywords = 3
  PdfMetadataCreator = 4
  PdfMetadataCreateDate = 5
  PdfMetadataModDate = 6
}

///|
/// A single PDF outline style flag.
///
/// Pass multiple flags with the array-based outline API; raw bitsets are also
/// available for pycairo compatibility.
#derive(Eq, Debug)
pub(all) enum PDFOutlineFlags {
  PdfOutlineOpen = 0x1
  PdfOutlineBold = 0x2
  PdfOutlineItalic = 0x4
}

///|
/// Selects human-readable or compact binary Cairo script output.
#derive(Eq, Debug)
pub(all) enum ScriptMode {
  ScriptModeAscii = 0
  ScriptModeBinary = 1
}

///|
/// Describes the byte order represented by text-to-glyph clusters.
#derive(Eq, Debug)
pub(all) enum TextClusterFlags {
  TextClusterNone = 0
  TextClusterBackward = 0x00000001
}

///|
/// The observer-surface mode values exposed by pycairo.
///
/// Cairoon's pycairo-compatibility surface currently exposes this enum only;
/// Cairo's native observer-surface extension is outside the portable API.
#derive(Eq, Debug)
pub(all) enum SurfaceObserverMode {
  SurfaceObserverNormal = 0
  SurfaceObserverRecordOperations = 0x1
}

///|
pub extend Antialias with Eq::{not_equal, equal}

///|
pub extend Antialias with @debug.Debug::{to_repr}

///|
pub extend DeviceType with Eq::{not_equal, equal}

///|
pub extend DeviceType with @debug.Debug::{to_repr}

///|
pub extend FillRule with Eq::{not_equal, equal}

///|
pub extend FillRule with @debug.Debug::{to_repr}

///|
pub extend HintMetrics with Eq::{not_equal, equal}

///|
pub extend HintMetrics with @debug.Debug::{to_repr}

///|
pub extend ColorMode with Eq::{not_equal, equal}

///|
pub extend ColorMode with @debug.Debug::{to_repr}

///|
pub extend Dither with Eq::{not_equal, equal}

///|
pub extend Dither with @debug.Debug::{to_repr}

///|
pub extend HintStyle with Eq::{not_equal, equal}

///|
pub extend HintStyle with @debug.Debug::{to_repr}

///|
pub extend SubpixelOrder with Eq::{not_equal, equal}

///|
pub extend SubpixelOrder with @debug.Debug::{to_repr}

///|
pub extend LineCap with Eq::{not_equal, equal}

///|
pub extend LineCap with @debug.Debug::{to_repr}

///|
pub extend LineJoin with Eq::{not_equal, equal}

///|
pub extend LineJoin with @debug.Debug::{to_repr}

///|
pub extend Filter with Eq::{not_equal, equal}

///|
pub extend Filter with @debug.Debug::{to_repr}

///|
pub extend Operator with Eq::{not_equal, equal}

///|
pub extend Operator with @debug.Debug::{to_repr}

///|
pub extend Extend with Eq::{not_equal, equal}

///|
pub extend Extend with @debug.Debug::{to_repr}

///|
pub extend FontSlant with Eq::{not_equal, equal}

///|
pub extend FontSlant with @debug.Debug::{to_repr}

///|
pub extend FontWeight with Eq::{not_equal, equal}

///|
pub extend FontWeight with @debug.Debug::{to_repr}

///|
pub extend PDFVersion with Eq::{not_equal, equal}

///|
pub extend PDFVersion with @debug.Debug::{to_repr}

///|
pub extend PathDataType with Eq::{not_equal, equal}

///|
pub extend PathDataType with @debug.Debug::{to_repr}

///|
pub extend RegionOverlap with Eq::{not_equal, equal}

///|
pub extend RegionOverlap with @debug.Debug::{to_repr}

///|
pub extend PDFMetadata with Eq::{not_equal, equal}

///|
pub extend PDFMetadata with @debug.Debug::{to_repr}

///|
pub extend PDFOutlineFlags with Eq::{not_equal, equal}

///|
pub extend PDFOutlineFlags with @debug.Debug::{to_repr}

///|
pub extend ScriptMode with Eq::{not_equal, equal}

///|
pub extend ScriptMode with @debug.Debug::{to_repr}

///|
pub extend TextClusterFlags with Eq::{not_equal, equal}

///|
pub extend TextClusterFlags with @debug.Debug::{to_repr}
