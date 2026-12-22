export default function BrandLogo({ className = "h-8 w-8" }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 36 36"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="9" fill="#059669" />
      <rect x="8" y="9" width="12" height="2.6" rx="1.3" fill="#ECFDF5" />
      <rect x="8" y="14.5" width="20" height="2.6" rx="1.3" fill="#A7F3D0" />
      <path
        d="M8 23.5H13L15.8 19.2L19.4 26.5L22.4 21.5L24.5 23.5H28"
        stroke="#FFFFFF"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
