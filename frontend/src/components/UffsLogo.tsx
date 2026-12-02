import clsx from "clsx";

type UffsLogoVariant = "dark" | "light" | "mark-dark" | "mark-light";

const SOURCES: Record<UffsLogoVariant, { src: string; alt: string }> = {
  /** Assinatura branca em fundo verde — sidebar, hero verde */
  dark: {
    src: "/brand/uffs-sidebar.png",
    alt: "Universidade Federal da Fronteira Sul",
  },
  /** Assinatura verde em fundo branco — cards claros */
  light: {
    src: "/brand/uffs-logo-light.jpg",
    alt: "Universidade Federal da Fronteira Sul",
  },
  /** Só o símbolo (fundo verde) */
  "mark-dark": {
    src: "/brand/uffs-mark-dark.png",
    alt: "UFFS",
  },
  /** Só o símbolo (fundo claro) */
  "mark-light": {
    src: "/brand/uffs-mark-light.jpg",
    alt: "UFFS",
  },
};

interface UffsLogoProps {
  variant?: UffsLogoVariant;
  className?: string;
  /** Largura máxima (assinatura) ou tamanho do mark */
  size?: "sm" | "md" | "lg" | "xl";
}

const SIZE_CLASS: Record<string, string> = {
  sm: "h-8 w-auto max-w-[160px]",
  md: "h-10 w-auto max-w-[200px]",
  lg: "h-14 w-auto max-w-[280px]",
  xl: "h-16 w-auto max-w-[360px]",
};

const MARK_SIZE: Record<string, string> = {
  sm: "h-8 w-8",
  md: "h-10 w-10",
  lg: "h-14 w-14",
  xl: "h-16 w-16",
};

/**
 * Logo oficial da UFFS.
 * - `dark`: fundo verde (sidebar / hero)
 * - `light`: fundo claro (login, cards)
 * - `mark-*`: só o símbolo
 */
export default function UffsLogo({
  variant = "dark",
  className,
  size = "md",
}: UffsLogoProps) {
  const { src, alt } = SOURCES[variant];
  const isMark = variant.startsWith("mark");

  return (
    <img
      src={src}
      alt={alt}
      className={clsx(
        "object-contain select-none",
        isMark ? MARK_SIZE[size] : SIZE_CLASS[size],
        className
      )}
      draggable={false}
    />
  );
}
