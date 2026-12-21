// The bridge status (sc/bridge/status) for people: one wording and one level for every screen.
#pragma once
#include <string>

// "online" -> "LINK OK", "game_offline" -> "GAME OFFLINE", ... Unknown values are uppercased
// with "_" as spaces.
inline std::string link_text(const std::string &s) {
  if (s == "online") return "LINK OK";
  if (s == "game_offline") return "GAME OFFLINE";
  if (s == "auth_failed") return "AUTH FAILED";
  if (s.empty() || s == "offline") return "BRIDGE OFFLINE";
  std::string out = s;
  for (auto &c : out) c = c == '_' ? ' ' : (char) toupper((unsigned char) c);
  return out;
}

// 0 nominal, 1 caution, 2 major.
inline int link_level(const std::string &s) {
  if (s == "online") return 0;
  if (s == "auth_failed") return 2;
  return 1;
}
