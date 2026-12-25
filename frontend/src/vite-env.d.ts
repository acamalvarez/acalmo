/// <reference types="vite/client" />

declare module "virtual:image-variants" {
  export interface ImageWidthVariant {
    width: number;
    webp?: string;
    avif?: string;
  }

  export interface ImageVariantEntry {
    baseWidth?: number;
    avif?: string;
    widths: ImageWidthVariant[];
  }

  export const IMAGE_VARIANTS: Record<string, ImageVariantEntry>;
}
