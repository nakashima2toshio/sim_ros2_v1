// 地図の上の位置（m）を、画面の位置（画素）に変える計算だけを置く。

/** map は /api/map の中身、scale は 1 マスを描く画素数。 */
export function toScreen(map, scale, x, y) {
  // 地図の左下の角から数えて、何マス目か。
  const column = (x - map.origin.x) / map.resolution
  const row = (y - map.origin.y) / map.resolution
  // 地図は下から上へ、画面は上から下へ数えるので、y だけひっくり返す。
  return { x: column * scale, y: (map.height - row) * scale }
}

/** data の値（-1 が不明、0 が通れる、100 が壁）を、灰色の濃さにする。 */
export function shade(value) {
  if (value < 0) return 190
  return value >= 50 ? 0 : 255
}
