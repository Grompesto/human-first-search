'use client';

type SearchRootsProps = {
    searchCount: number;
};

export default function SearchRoots({ searchCount }: SearchRootsProps) {
    if (searchCount <= 0 || searchCount > 5) {
        return null;
    }

    return (
        <div
            aria-hidden="true"
            className="w-full flex items-start pl-6 -mt-1 pointer-events-none select-none overflow-hidden"
        >
            <svg
                width="180"
                height="28"
                viewBox="0 0 180 28"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                className="text-sage/70"
            >
                <path
                    d="M16 0C16 10 10 17 4 25"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                />
                <path
                    d="M16 8C22 13 28 19 34 26"
                    stroke="currentColor"
                    strokeWidth="1.35"
                    strokeLinecap="round"
                />
                <path
                    d="M64 0C64 11 60 18 55 26"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                />
                <path
                    d="M64 7C70 12 75 18 81 24"
                    stroke="currentColor"
                    strokeWidth="1.25"
                    strokeLinecap="round"
                />
                <path
                    d="M118 0C118 9 124 17 132 25"
                    stroke="currentColor"
                    strokeWidth="1.4"
                    strokeLinecap="round"
                />
            </svg>
        </div>
    );
}