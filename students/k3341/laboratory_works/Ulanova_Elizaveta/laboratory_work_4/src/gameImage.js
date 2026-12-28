import chess from "./assets/chess.png";
import defaultImage from "./assets/meeting-cover.png";

export function gameImage(title = "") {
  const name = title.toLowerCase();

  return name.includes("шахмат") || name.includes("chess")
    ? chess
    : defaultImage;
}
