import { cookies } from "next/headers";
import HomeClient from "./home-client";

export default function Page() {
  const initialTheme = cookies().get("ragus-theme")?.value === "dark" ? "dark" : "light";

  return <HomeClient initialTheme={initialTheme} />;
}
