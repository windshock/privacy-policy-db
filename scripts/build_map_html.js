const fs = require('fs');
const path = require('path');

const jsonPath = path.join(__dirname, '../docs/flow-map/parsed_all_policies_v3.json');
const templatePath = path.join(__dirname, '../docs/flow-map/network_map.html');
const outputPath = path.join(__dirname, '../docs/flow-map/network_map_optimized.html');

const data = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
const template = fs.readFileSync(templatePath, 'utf8');

let nodes = [];
let edges = [];
const ecosystemSet = new Set();
const ecosystemCounts = {};

// 먼저 모든 수탁사/제3자의 등장 횟수를 카운트
for (const company of data) {
  const allTargets = [
    ...company.data_outsourcing.map(o => o.trustee),
    ...company.third_party_provision.map(t => t.recipient)
  ];
  for (const target of allTargets) {
    ecosystemCounts[target] = (ecosystemCounts[target] || 0) + 1;
  }
}

// 필터링 기준: 3개 기업 이상이 공통으로 사용하는 허브(Hub)만 남김
const MIN_CONNECTIONS = 3;

for (let i = 0; i < data.length; i++) {
  const company = data[i];
  const cId = `C_${i}`;
  
  const allTargets = [
    ...company.data_outsourcing.map(o => ({name: o.trustee, type: '위탁', color: '#ff9800'})),
    ...company.third_party_provision.map(t => ({name: t.recipient, type: '제3자', color: '#f44336'}))
  ];

  // 허브에 연결되는 기업만 노드로 그림 (고립된 노드 제거)
  const connectedHubs = allTargets.filter(t => ecosystemCounts[t.name] >= MIN_CONNECTIONS);
  
  if (connectedHubs.length > 0) {
    nodes.push(`{ id: '${cId}', label: '${company.company_name}', color: '#4caf50', font: {color: 'white', size: 10}, shape: 'dot', size: 8 }`);
    
    for (const target of connectedHubs) {
      ecosystemSet.add(target.name);
      const edgeColor = target.type === '위탁' ? '#ff9800' : '#f44336';
      const dashes = target.type === '위탁';
      edges.push(`{ from: '${cId}', to: 'E_${target.name}', color: {color: '${edgeColor}', opacity: 0.4}, dashes: ${dashes}, arrows: 'to' }`);
    }
  }
}

// 생태계 허브 노드 생성
for (const ecoName of ecosystemSet) {
  const count = ecosystemCounts[ecoName];
  const size = Math.min(60, 15 + count * 1.5); // 허브 크기
  // 카카오, 네이버, AWS 등 엄청난 집중을 받는 곳은 눈에 띄게
  let color = '#00bcd4';
  if (count >= 30) color = '#e91e63'; // 초거대 허브 (핫핑크)
  else if (count >= 10) color = '#9c27b0'; // 대형 허브 (보라)
  
  // 허브가 크고 연결이 많을수록 질량(Mass)을 무겁게 주어 중앙의 블랙홀 역할을 하도록 함
  const mass = 1 + count / 5;
  
  const label = `${ecoName}\\n(${count}곳 연결)`;
  nodes.push(`{ id: 'E_${ecoName}', label: '${label}', color: '${color}', font: {color: 'white', size: ${Math.min(30, 12 + count/3)}}, shape: 'box', mass: ${mass} }`);
}

// 템플릿 치환
const nodeStr = `var nodes = [\n  ${nodes.join(',\n  ')}\n];`;
const edgeStr = `var edges = [\n  ${edges.join(',\n  ')}\n];`;

let html = template.replace(/var nodes = \[\s*[\s\S]*?\];/m, nodeStr);
html = html.replace(/var edges = \[\s*[\s\S]*?\];/m, edgeStr);

// 사용자(User) 노드가 너무 많은 선을 만들어서 지저분해지므로 타이틀 수정 및 User 관련 선 삭제 (템플릿에 없으면 무시)
html = html.replace("<h1>🕸️ 개인정보 생태계 네트워크 맵 (Node-Edge Graph)</h1>", "<h1>🕸️ 핵심 개인정보 생태계 맵 (거대 인프라 집중도)</h1>");
html = html.replace("<p>드래그하여 노드를 움직이거나 휠로 줌인/줌아웃 할 수 있습니다. 여러 기업이 특정 수탁사에 집중되는 현상을 한눈에 파악할 수 있습니다.</p>", "<p>※ 3개 이상의 기업이 공통으로 사용하는 '핵심 수탁사(Hub)'만 필터링한 최적화 맵입니다. (로딩 완료 시 물리엔진 자동 정지)</p>");

// 렉 방지를 위해 자리를 다 잡으면 물리 엔진을 끄는 이벤트 리스너 추가
const physicsStopScript = `
    // 무거운 연산은 화면 뒤에서 미리 끝내도록 설정 (버벅임 방지)
    options.physics.stabilization = { enabled: true, iterations: 300 };
    options.physics.forceAtlas2Based.centralGravity = 0.015; // 중앙으로 당기는 힘 강화
    
    var network = new vis.Network(container, data, options);
    
    console.log("물리 엔진으로 노드 자리를 잡는 중...");
    
    // 계산이 끝나고 맵이 화면에 나타나면 즉시 물리연산 완전 정지 (렉 제로)
    network.on("stabilizationIterationsDone", function () {
        console.log("렌더링 최적화 적용 완료. 물리 엔진 정지.");
        network.setOptions( { physics: false } );
    });
`;

html = html.replace("var network = new vis.Network(container, data, options);", physicsStopScript);

// 물리옵션 자체도 조금 더 헐겁게 세팅 (초기 로딩속도 향상)
html = html.replace("springLength: 200,", "springLength: 300,");

fs.writeFileSync(outputPath, html, 'utf8');
console.log(`Generated OPTIMIZED network map at: ${outputPath}`);
