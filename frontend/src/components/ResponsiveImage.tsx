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

  const avifCandidates = [
    ...entry.widths.filter((v) => v.avif).map((v) => `${v.avif} ${v.width}w`),
    ...(entry.avif ? [`${entry.avif} ${width}w`] : []),
  ];
  const webpCandidates = [
    ...entry.widths.filter((v) => v.webp).map((v) => `${v.webp} ${v.width}w`),
    `${src} ${width}w`,
  ];

  const hasResponsiveAvif = avifCandidates.length > 0;
  const hasResponsiveWebp = entry.widths.some((v) => v.webp);

  if (!hasResponsiveAvif && !hasResponsiveWebp) {
    return img;
  }

  return (
    <picture>
      {hasResponsiveAvif && (
        <source
          type="image/avif"
          srcSet={entry.widths.length > 0 ? avifCandidates.join(", ") : entry.avif}
          sizes={entry.widths.length > 0 ? sizes : undefined}
        />
      )}
      {hasResponsiveWebp && (
        <source type="image/webp" srcSet={webpCandidates.join(", ")} sizes={sizes} />
      )}
      {img}
    </picture>
  );
}
