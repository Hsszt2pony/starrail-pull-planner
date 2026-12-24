import { useState } from "react";

interface CharacterAvatarProps {
  icon?: string;
  name: string;
  rarity?: number;
  size?: "xs" | "sm" | "md" | "lg";
}

const SIZE_CLASSES = {
  xs: "h-5 w-5 text-[9px]",
  sm: "h-7 w-7 text-[10px]",
  md: "h-11 w-11 text-xs",
  lg: "h-12 w-12 text-xs",
};

export function CharacterAvatar({
  icon,
  name,
  rarity = 5,
  size = "md",
}: CharacterAvatarProps) {
  const [failed, setFailed] = useState(false);
  const canShowImg = Boolean(icon && icon.startsWith("/api/assets/") && !failed);
  const borderCls =
    rarity >= 5
      ? "border-amber-400/55 bg-gradient-to-b from-amber-500/20 to-slate-900"
      : "border-violet-400/50 bg-gradient-to-b from-violet-500/20 to-slate-900";

  return (
    <div
      className={`relative flex shrink-0 items-center justify-center overflow-hidden rounded-full border font-bold ${SIZE_CLASSES[size]} ${borderCls}`}
    >
      {canShowImg ? (
        <img
          src={icon}
          alt={name}
          loading="lazy"
          onError={() => setFailed(true)}
          className="h-full w-full object-cover"
        />
      ) : (
        <span className={rarity >= 5 ? "text-amber-200" : "text-violet-200"}>
          {rarity}★
        </span>
      )}
    </div>
  );
}
