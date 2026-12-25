import { IMAGE_VARIANTS } from "virtual:image-variants";

interface ResponsiveImageProps {
  src: string;
  alt: string;
  width: number;
  height: number;
  sizes?: string;
  loading?: "eager" | "lazy";
  fetchPriority?: "high" | "low" | "auto";
  decoding?: "async" | "sync" | "auto";
  className?: string;
}

export function ResponsiveImage({
  src,
  alt,
  width,
  height,
  sizes,
  loading,
  fetchPriority,
  decoding = "async",
  className,
}: ResponsiveImageProps) {
  const entry = IMAGE_VARIANTS[src];

  const img = (
    <img
      src={src}
      alt={alt}
      width={width}
      height={height}
      loading={loading}
      fetchPriority={fetchPriority}
      decoding={decoding}
      className={className}
    />
  );

  if (!entry) {
    return img;
  }

  const fullWidth = entry.baseWidth ?? width;
  const hasResponsiveAvifWidths = entry.widths.some((v) => v.avif);
  const avifCandidates = hasResponsiveAvifWidths
    ? [
        ...entry.widths.filter((v) => v.avif).map((v) => `${v.avif} ${v.width}w`),
        ...(entry.avif ? [`${entry.avif} ${fullWidth}w`] : []),
      ]
    : [];
  const hasResponsiveWebp = entry.widths.some((v) => v.webp);
  const webpCandidates = hasResponsiveWebp
    ? [
        ...entry.widths.filter((v) => v.webp).map((v) => `${v.webp} ${v.width}w`),
        `${src} ${fullWidth}w`,
      ]
    : [];

  const hasAvifSource = hasResponsiveAvifWidths || Boolean(entry.avif);

  if (!hasAvifSource && !hasResponsiveWebp) {
    return img;
  }

  return (
    <picture>
      {hasAvifSource && (
        <source
          type="image/avif"
          srcSet={hasResponsiveAvifWidths ? avifCandidates.join(", ") : entry.avif}
          sizes={hasResponsiveAvifWidths ? sizes : undefined}
        />
      )}
      {hasResponsiveWebp && (
        <source type="image/webp" srcSet={webpCandidates.join(", ")} sizes={sizes} />
      )}
      {img}
    </picture>
  );
}
