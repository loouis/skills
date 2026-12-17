import type { ComponentPropsWithoutRef, ReactNode } from "react";
import "./button-underline.css";

type Props = {
  children: ReactNode;
  icon?: ReactNode;
  underline?: "sweep" | "reveal";
} & (
  | (ComponentPropsWithoutRef<"a"> & { href: string })
  | (ComponentPropsWithoutRef<"button"> & { href?: never })
);

const arrow = (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" focusable="false">
    <path d="M7 17 17 7M7 7h10v10" />
  </svg>
);

export function ButtonUnderline({
  children, className, icon = arrow, underline = "sweep", ...props
}: Props) {
  const shared = {
    className: className ? "button-underline " + className : "button-underline",
    "data-underline": underline,
  };
  const label = <span>
    {children}
    {icon != null && icon !== false && <span data-icon="" aria-hidden="true">{icon}</span>}
  </span>;
  return props.href !== undefined
    ? <a {...props} {...shared}>{label}</a>
    : <button type="button" {...props} {...shared}>{label}</button>;
}
