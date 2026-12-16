// 바인더 빈칸 데이터 — binder.html이 쓴다.
// 카드를 구하면 missing에서 그 줄만 지운다. missing이 비면 "다 모은 세트"로 내려간다.
(function () {
  "use strict";
  // name: boxes.js의 BOX_PRICES 이름과 똑같이. total: 기본 카드 장수. checked: 마지막으로 확인한 날.
  // missing: [번호, 이름, 등급(모르면 "")]. note: 따로 적어 둘 말(없으면 생략).
  // copy: 같은 세트를 한 벌 더 모을 때 붙이는 이름(예: "2세트"). 없으면 생략.
  window.BINDERS = [
    { name: "30th CELEBRATION", total: 103, checked: "2026-11-20", missing: [] },
    { name: "30th CELEBRATION", copy: "2세트", total: 103, checked: "2026-12-16", missing: [
      ["040", "피카츄 (피카츄 24/30)", ""],
      ["057", "뮤 ex", ""]
    ] },
    { name: "스톰에메랄다", total: 76, checked: "2026-12-03", missing: [
      ["009", "메가갑주무사 ex", "RR"],
      ["015", "히트로토무 ex", "RR"]
    ] },
    { name: "메가심포니아", total: 63, checked: "2026-12-11", missing: [
      ["006", "단단지", "U"],
      ["047", "망망이", "C"],
      ["049", "메가라티아스 ex", "RR"],
      ["051", "메가캥카 ex", "RR"]
    ] },
    { name: "메가브레이브", total: 63, checked: "2026-12-10", missing: [
      ["038", "메가앱솔 ex", "RR"],
      ["047", "디아루가", "R"]
    ] },
    { name: "열풍의 아레나", total: 63, checked: "2026-12-14", missing: [
      ["040", "제라오라", "R"],
      ["052", "페퍼의 마피티프 ex", "RR"]
    ] },
    { name: "나이트원더러", total: 64, checked: "2026-12-11", missing: [
      ["021", "크레세리아", "R"],
      ["037", "이야후 ex", "RR"],
      ["042", "대왕끼리동", "R"],
      ["054", "데인저러스 광선", "ACE"],
      ["063", "뉴트럴센터", "ACE"]
    ] },
    { name: "크림슨헤이즈", total: 66, checked: "2026-12-16", missing: [
      ["009", "그우린차 ex", "RR"],
      ["022", "피오네", "C"],
      ["027", "썬더", "R"],
      ["033", "무쇠가시 ex", "RR"],
      ["040", "우렁찬꼬리 ex", "RR"],
      ["058", "하이퍼 아로마", "ACE"]
    ] }
  ];
})();
