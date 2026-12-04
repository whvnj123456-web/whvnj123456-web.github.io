// 게임 쿠폰함 — data/coupons.json 을 읽어 보여 준다.
// 외부(게임사 글)에서 온 글자는 모두 textContent 로만 넣는다. innerHTML 을 쓰지 않는다.
"use strict";

const 데이터주소 = "data/coupons.json";
const 새것시간 = 48 * 3600 * 1000; // 처음 본 지 48시간 안이면 NEW
const 급함시간 = 48 * 3600 * 1000; // 48시간 안에 끝나면 강조
const 내게임키 = "내게임";

const 상태 = { 자료: null, 탭: "전체", 찾기: "", 내게임: new Set(JSON.parse(localStorage.getItem(내게임키) || "[]")) };

const $ = (id) => document.getElementById(id);
function 만들기(태그, 속성 = {}, ...자식) {
  const 요소 = document.createElement(태그);
  for (const [키, 값] of Object.entries(속성)) {
    if (키 === "글") 요소.textContent = 값;
    else if (키 === "반") 요소.className = 값;
    else if (키.startsWith("on")) 요소.addEventListener(키.slice(2), 값);
    else 요소.setAttribute(키, 값);
  }
  for (const 자 of 자식) if (자) 요소.append(자);
  return 요소;
}
function 안전주소(주소) {
  try { const u = new URL(주소); return u.protocol === "https:" ? u.href : null; } catch { return null; }
}
function 바깥링크(글, 주소) {
  const 안전 = 안전주소(주소);
  return 안전 ? 만들기("a", { href: 안전, target: "_blank", rel: "noopener noreferrer", 글 }) : null;
}

function 배지색(글) {
  let 합 = 0;
  for (const 자 of 글) 합 = (합 * 31 + 자.codePointAt(0)) >>> 0;
  return `hsl(${합 % 360} 55% 45%)`;
}
function 몇전(시각) {
  const 분 = Math.round((Date.now() - 시각) / 60000);
  if (분 < 1) return "방금";
  if (분 < 60) return `${분}분 전`;
  const 시간 = Math.round(분 / 60);
  if (시간 < 24) return `${시간}시간 전`;
  return `${Math.round(시간 / 24)}일 전`;
}
function 남은시간(만료) {
  const 남음 = 만료 - Date.now();
  const 날짜 = new Date(만료).toLocaleString("ko-KR", { month: "long", day: "numeric", hour: "2-digit", minute: "2-digit" });
  if (남음 < 3600 * 1000) return `${Math.max(1, Math.round(남음 / 60000))}분 남음 · ${날짜}까지`;
  if (남음 < 48 * 3600 * 1000) return `${Math.round(남음 / 3600000)}시간 남음 · ${날짜}까지`;
  return `${Math.floor(남음 / 86400000)}일 남음 · ${날짜}까지`;
}

function 알림(글) {
  const 상자 = $("알림");
  상자.textContent = 글;
  상자.classList.add("보임");
  clearTimeout(알림.타이머);
  알림.타이머 = setTimeout(() => 상자.classList.remove("보임"), 1600);
}
async function 복사(코드) {
  try {
    await navigator.clipboard.writeText(코드);
  } catch {
    const 임시 = 만들기("textarea", { readonly: "" });
    임시.value = 코드;
    document.body.append(임시);
    임시.select();
    document.execCommand("copy");
    임시.remove();
  }
  알림(`${코드} 복사했어요`);
}

function 별바꾸기(게임코드) {
  if (상태.내게임.has(게임코드)) 상태.내게임.delete(게임코드);
  else 상태.내게임.add(게임코드);
  localStorage.setItem(내게임키, JSON.stringify([...상태.내게임]));
  그리기();
}

function 쿠폰줄(쿠폰) {
  const 만료 = 쿠폰.만료 ? Date.parse(쿠폰.만료) : null;
  const 새것 = Date.now() - Date.parse(쿠폰.처음본시각) < 새것시간;
  const 기간글 = 만료 ? 남은시간(만료) : "기간 미표기 · 공식 글에서 확인하세요";
  const 급함 = 만료 && 만료 - Date.now() < 급함시간;
  return 만들기("div", { 반: "쿠폰" },
    만들기("div", { 반: "코드줄" },
      만들기("button", { 반: "코드", 글: 쿠폰.코드, title: "눌러서 복사", "aria-label": `${쿠폰.코드} 복사`, onclick: () => 복사(쿠폰.코드) }),
      새것 ? 만들기("span", { 반: "새것", 글: "NEW" }) : null,
      만들기("span", { 반: "복사표", 글: "눌러서 복사" })),
    쿠폰.보상 ? 만들기("div", { 반: "보상", 글: 쿠폰.보상 }) : null,
    만들기("div", { 반: 급함 ? "기간 급함" : "기간", 글: 기간글 }),
    만들기("div", { 반: "원문" }, 바깥링크(`공식 글: ${쿠폰.글제목 || "원문 보기"}`, 쿠폰.출처)));
}

function 게임카드(게임, 쿠폰들) {
  const 켜짐 = 상태.내게임.has(게임.코드);
  return 만들기("section", { 반: "게임" },
    만들기("div", { 반: "게임-머리" },
      만들기("div", { 반: "배지", style: `background:${배지색(게임.이름)}`, "aria-hidden": "true", 글: [...게임.이름.replace(/\s/g, "")][0] || "?" }),
      만들기("div", { 반: "게임-이름" }, 만들기("h2", { 글: 게임.이름 }), 만들기("p", { 글: `쿠폰 ${쿠폰들.length}개` })),
      만들기("button", { 반: 켜짐 ? "별 켜짐" : "별", 글: 켜짐 ? "★" : "☆", "aria-pressed": String(켜짐), "aria-label": `${게임.이름} 내 게임에 ${켜짐 ? "빼기" : "넣기"}`, onclick: () => 별바꾸기(게임.코드) })),
    만들기("div", { 반: "게임-링크" }, 바깥링크("쿠폰 입력하러 가기", 게임.입력페이지), 바깥링크("공식 포럼", 게임.포럼)),
    ...쿠폰들.map(쿠폰줄));
}

function 그리기() {
  const 자료 = 상태.자료;
  if (!자료) return;
  const 지금 = Date.now();
  const 찾기 = 상태.찾기.trim().toLowerCase();
  const 묶음 = new Map(자료.게임.map((g) => [g.코드, []]));
  for (const 쿠폰 of 자료.쿠폰) {
    if (쿠폰.만료 && Date.parse(쿠폰.만료) <= 지금) continue; // 자료가 늦게 갱신돼도 끝난 건 숨긴다
    묶음.get(쿠폰.게임)?.push(쿠폰);
  }
  const 보일게임 = 자료.게임.filter((g) => {
    if (상태.탭 === "내게임" && !상태.내게임.has(g.코드)) return false;
    if (!찾기) return true;
    return g.이름.toLowerCase().includes(찾기) || 묶음.get(g.코드).some((c) => c.코드.toLowerCase().includes(찾기));
  });
  const 있음 = 보일게임.filter((g) => 묶음.get(g.코드).length);
  const 없음 = 보일게임.filter((g) => !묶음.get(g.코드).length);
  const 최신 = (g) => Math.max(...묶음.get(g.코드).map((c) => Date.parse(c.처음본시각)));
  있음.sort((a, b) => 최신(b) - 최신(a) || a.이름.localeCompare(b.이름, "ko"));

  const 목록 = $("목록");
  목록.replaceChildren(...있음.map((g) => 게임카드(g, 묶음.get(g.코드))));
  if (!있음.length) {
    목록.append(만들기("p", { 반: "비었음", 글: 상태.탭 === "내게임" && !상태.내게임.size
      ? "게임 이름 옆 ☆ 를 눌러 내 게임을 골라 두세요."
      : "지금 쓸 수 있는 쿠폰이 없어요." }));
  }
  const 빈게임 = $("빈게임");
  빈게임.hidden = !없음.length;
  $("빈게임-제목").textContent = `지금 쿠폰이 없는 게임 ${없음.length}개`;
  $("빈게임-목록").replaceChildren(...없음.map((g) => 만들기("li", {}, 바깥링크(g.이름, g.포럼) || 만들기("span", { 글: g.이름 }))));
}

function 탭바꾸기(탭) {
  상태.탭 = 탭;
  for (const [id, 이름] of [["탭-전체", "전체"], ["탭-내게임", "내게임"]]) {
    $(id).classList.toggle("켜짐", 이름 === 탭);
    $(id).setAttribute("aria-selected", String(이름 === 탭));
  }
  그리기();
}

async function 불러오기() {
  try {
    const 응답 = await fetch(데이터주소, { cache: "no-cache" });
    if (!응답.ok) throw new Error(응답.status);
    상태.자료 = await 응답.json();
    const 갱신 = Date.parse(상태.자료.갱신시각);
    $("갱신").textContent = `${몇전(갱신)} 확인`;
    $("갱신").title = new Date(갱신).toLocaleString("ko-KR");
    $("출처수").textContent = `넷마블 공식 포럼 ${상태.자료.게임.length}개 게임을 확인합니다.`;
    그리기();
  } catch (오류) {
    $("갱신").textContent = "불러오기 실패";
    $("목록").replaceChildren(만들기("p", { 반: "비었음", 글: "쿠폰 자료를 불러오지 못했어요. 인터넷 연결을 확인해 주세요." }));
  }
}

$("찾기").addEventListener("input", (e) => { 상태.찾기 = e.target.value; 그리기(); });
$("탭-전체").addEventListener("click", () => 탭바꾸기("전체"));
$("탭-내게임").addEventListener("click", () => 탭바꾸기("내게임"));
document.addEventListener("visibilitychange", () => { if (!document.hidden) 불러오기(); });
불러오기();

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
}
