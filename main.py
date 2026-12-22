"""Interactive Pygame simulator. Run: python main.py"""
import csv
from pathlib import Path
from datetime import datetime
import pygame as pg
from search import (ALGORITHMS, PRESETS, ROWS, COLS, Grid, Stats, search,
                    advance, solve, experiments, record)

HERE = Path(__file__).resolve().parent
W, H = 1180, 820
GX, GY, CELL = 32, 138, 64
BG = '#101820'; PANEL = '#18242e'; BORDER = '#354652'; FG = '#edf5f6'
MUTED = '#a6b9c3'; TEAL = '#49d8b6'; BLUE = '#408cda'; AMBER = '#f4ad54'
FLOOR = {0:'#26323d', 1:'#d5e4e7', 3:'#f2d18e', 5:'#c3a1ed'}
SHORT = ['Random', 'Pseudorandom', 'BFS tree', 'BFS graph', 'DFS tree', 'DFS graph', 'Uniform cost', 'Iterative deepening']
TOOLS = [('Wall', 'wall'), ('Floor 1', 'floor'), ('Carpet 3', 'carpet'), ('Rough 5', 'rough'), ('Dirt', 'dirt'), ('Robot start', 'start')]
RUNS = list(experiments())

class App:
    def __init__(self):
        pg.init()
        self.screen = pg.display.set_mode((W,H), pg.SCALED | pg.RESIZABLE)
        pg.display.set_caption('Smart Cleaning Robot | Uninformed Search Lab')
        self.clock = pg.time.Clock()
        self.fonts = {s: pg.font.SysFont('segoeui', s) for s in [14,16,18,20,24,32]}
        self.buttons = []
        self.grid = Grid.preset(next(iter(PRESETS)))
        self.algorithm = ALGORITHMS[0]; self.limit = 10000; self.seed = 42
        self.tool = 'wall'; self.speed = 20; self.run_index = 0
        self.stats = Stats(); self.gen = None; self.result = None; self.current = self.grid.initial()
        self.paused = False; self.acc = 0.0; self.history = []; self.compare = False; self.scroll = 0
        self.replay = False; self.play_index = 0; self.message = 'Choose a preset or edit cells, then start a search.'
        self.load_run(0)

    def text(self, text, x, y, s=16, color=FG):
        self.screen.blit(self.fonts[s].render(str(text), True, color), (x,y))

    def box(self, rect, color=PANEL, radius=10, outline=None):
        pg.draw.rect(self.screen, color, rect, border_radius=radius)
        if outline: pg.draw.rect(self.screen, outline, rect, 1, border_radius=radius)

    def btn(self, label, rect, callback, active=False, enabled=True):
        rect = pg.Rect(rect)
        fill = '#216251' if active else '#243542' if enabled else '#202b34'
        self.box(rect, fill, 7, TEAL if active else BORDER)
        font = self.fonts[16]; surf = font.render(label, True, FG if enabled else '#637682')
        self.screen.blit(surf, surf.get_rect(center=rect.center))
        if enabled: self.buttons.append((rect,callback))

    def clear_search(self):
        self.gen = None; self.result = None; self.stats = Stats(); self.current = self.grid.initial()
        self.paused = False; self.replay = False; self.play_index = 0; self.acc = 0

    def load_run(self, i):
        self.run_index = i % len(RUNS)
        self.algorithm, name, self.limit, self.seed = RUNS[self.run_index]
        self.grid = Grid.preset(name); self.clear_search()
        self.message = f'Experiment {self.run_index+1}/24 loaded. Press Start search.'

    def choose_map(self, name):
        self.grid = Grid.preset(name); self.run_index = -1; self.clear_search()
        self.limit = 600 if name.startswith('D -') else 10000
        self.message = 'Map loaded. Start a search with the selected algorithm.'

    def choose_algo(self, index):
        self.algorithm = ALGORITHMS[index]; self.run_index = -1; self.clear_search()
        self.message = f'Selected {self.algorithm}.'

    def edit(self, r, c, right=False):
        if self.gen or self.replay: return
        p = (r,c); tool = 'floor' if right else self.tool
        if tool == 'start':
            self.grid.tiles[r][c] = max(1,self.grid.tiles[r][c]); self.grid.start = p; self.grid.dirt.discard(p)
        elif tool == 'dirt':
            if p == self.grid.start: return
            if p in self.grid.dirt: self.grid.dirt.remove(p)
            else:
                self.grid.tiles[r][c] = max(1,self.grid.tiles[r][c]); self.grid.dirt.add(p)
        elif tool == 'wall':
            if p == self.grid.start: return
            self.grid.tiles[r][c] = 0; self.grid.dirt.discard(p)
        else:
            self.grid.tiles[r][c] = {'floor':1,'carpet':3,'rough':5}[tool]
            if right: self.grid.dirt.discard(p)
        self.grid.name = 'Custom'; self.run_index = -1; self.clear_search()
        self.message = 'Custom environment updated.'

    def blank(self):
        self.grid = Grid.blank(); self.run_index = -1; self.clear_search(); self.message = 'Blank grid: place walls and dirt.'

    def start(self):
        if self.gen: return
        if not self.grid.dirt:
            self.message = 'Place at least one dirty cell before running.'; return
        self.clear_search(); self.gen = search(self.grid, self.algorithm, self.limit, self.seed, self.stats)
        self.message = 'Searching. Blue cells are explored positions; robot marks current search state.'

    def finish(self, result):
        self.result = result; self.gen = None; self.paused = False
        if result.node: self.current = result.node.state
        self.history.append(record(self.grid, self.algorithm, self.limit, self.seed, result))
        self.message = ('All dirt cleaned. Gold line is the solution route.' if result.status == 'SUCCESS'
                        else f'{result.status}: no complete cleaning solution in this run.')
        self.save_history()

    def save_history(self):
        if not self.history: return
        try:
            with (HERE/'gui_results.csv').open('w',newline='',encoding='utf-8') as f:
                writer = csv.DictWriter(f,fieldnames=list(self.history[0])); writer.writeheader(); writer.writerows(self.history)
        except OSError as e: self.message = f'Could not write GUI results: {e}'

    def change_setting(self, name, value):
        setattr(self,name,value)
        if name != 'speed': self.run_index = -1; self.clear_search()

    def play(self):
        if not self.result or self.result.status != 'SUCCESS': return
        self.replay = True; self.play_index = 0; self.current = self.grid.initial(); self.acc = 0
        self.message = 'Replaying the actual cleaning route.'

    def screenshot(self):
        try:
            folder = HERE/'screenshots'; folder.mkdir(exist_ok=True)
            prefix = f'run_{self.run_index+1:02d}' if self.run_index >= 0 else 'custom'
            path = folder/f'{prefix}_{datetime.now():%Y%m%d_%H%M%S_%f}.png'
            pg.image.save(self.screen, str(path)); self.message = f'Screenshot saved: {path.name}'
        except OSError as e: self.message = f'Screenshot failed: {e}'

    def all_runs(self):
        if self.gen or self.replay: return
        self.history = []
        for algo,name,limit,seed in RUNS:
            grid = Grid.preset(name); result = solve(grid,algo,limit,seed)
            self.history.append(record(grid,algo,limit,seed,result))
        self.save_history(); self.compare = True; self.scroll = 0
        self.message = 'All 24 experiments recorded in gui_results.csv.'

    def update(self, dt):
        if self.gen and not self.paused:
            self.acc += dt * self.speed
            n = min(int(self.acc), 400); self.acc -= n
            for _ in range(n):
                state,result = advance(self.gen,self.stats)
                if result is not None: self.finish(result); break
                self.current = state
        elif self.replay and self.result:
            self.acc += dt*6
            if self.acc >= 1:
                self.acc -= 1; self.play_index += 1
                path = self.result.path
                if self.play_index >= len(path):
                    self.replay = False; self.message = 'Replay complete.'; return
                self.current = path[self.play_index], self.current[1] - {path[self.play_index]}

    def draw_grid(self):
        self.text('ENVIRONMENT',32,110,14,MUTED)
        self.text(self.grid.name,174,105,20)
        route = self.result.path if self.result and self.result.status == 'SUCCESS' else []
        route_cells = set(route)
        for r in range(ROWS):
            for c in range(COLS):
                p = (r,c); tile = self.grid.tiles[r][c]
                x,y = GX+c*CELL,GY+r*CELL
                area = pg.Rect(x+2,y+2,CELL-4,CELL-4)
                fill = FLOOR[tile]
                if p in self.stats.cells and tile: fill = '#7cb9e2'
                if p in route_cells: fill = '#e1c46e'
                self.box(area, fill, 6)
                if not tile:
                    pg.draw.line(self.screen,'#465766',(x+14,y+14),(x+50,y+50),2)
                    pg.draw.line(self.screen,'#465766',(x+50,y+14),(x+14,y+50),2)
                else:
                    self.text(tile,x+7,y+5,14,'#273b47')
        if len(route)>1:
            points = [(GX+c*CELL+CELL//2,GY+r*CELL+CELL//2) for r,c in route]
            pg.draw.lines(self.screen,'#986b11',False,points,4)
        for r,c in self.grid.dirt:
            center = (GX+c*CELL+CELL//2,GY+r*CELL+CELL//2)
            cleaned = (r,c) not in self.current[1]
            pg.draw.circle(self.screen,'#237e62' if cleaned else '#a63b49',center,13)
            if cleaned:
                x,y = center; pg.draw.lines(self.screen,'#ffffff',False,[(x-6,y),(x-1,y+5),(x+7,y-5)],3)
            else: pg.draw.circle(self.screen,'#ffe8e3',center,5)
        sr,sc=self.grid.start; self.text('S',GX+sc*CELL+CELL-18,GY+sr*CELL+CELL-21,14,'#25483b')
        r,c = self.current[0]; x,y = GX+c*CELL+CELL//2,GY+r*CELL+CELL//2
        pg.draw.circle(self.screen,'#123e55',(x,y),20); pg.draw.circle(self.screen,TEAL,(x,y),20,3)
        pg.draw.circle(self.screen,FG,(x-6,y-3),3); pg.draw.circle(self.screen,FG,(x+6,y-3),3)
        pg.draw.line(self.screen,FG,(x-6,y+7),(x+6,y+7),2)
        for i,(col,label) in enumerate([('#26323d','Wall'),(FLOOR[1],'Floor 1'),(FLOOR[3],'Carpet 3'),(FLOOR[5],'Rough 5'),('#a63b49','Dirt'),('#7cb9e2','Explored'),('#e1c46e','Route')]):
            x=32+i*84; self.box((x,604,13,13),col,3); self.text(label,x+17,601,14,MUTED)

    def draw_main(self):
        idle = not self.gen and not self.replay
        self.draw_grid()
        self.text('EDIT GRID',32,638,14,MUTED)
        for i,(label,tool) in enumerate(TOOLS):
            self.btn(label,(32+i*96,660,90,35),lambda t=tool:setattr(self,'tool',t),self.tool==tool,idle)
        self.btn('Blank grid',(32,704,134,36),self.blank,enabled=idle)
        self.btn('Reset search',(176,704,134,36),self.clear_search)
        self.btn('Replay route',(320,704,134,36),self.play,enabled=bool(self.result and self.result.status=='SUCCESS' and idle))
        self.btn('Save screenshot',(464,704,144,36),self.screenshot)
        self.text('Left-click to edit | Right-click to restore normal floor',32,750,16,MUTED)
        self.box((632,92,520,661),PANEL,12)
        x=650
        self.text('SEARCH ALGORITHM',x,107,14,MUTED)
        for i,label in enumerate(SHORT):
            self.btn(label,(x+(i%2)*244,130+(i//2)*39,236,33),lambda k=i:self.choose_algo(k),self.algorithm==ALGORITHMS[i],idle)
        self.text('EXPERIMENT MAP',x,296,14,MUTED)
        for i,name in enumerate(PRESETS):
            self.btn(name,(x+(i%2)*244,318+(i//2)*39,236,33),lambda n=name:self.choose_map(n),self.grid.name==name,idle)
        self.text(f'Step cap: {self.limit:,}',x,405,16)
        self.btn('-', (x+132,401,32,30),lambda:self.change_setting('limit',max(100,self.limit//2)),enabled=idle)
        self.btn('+', (x+170,401,32,30),lambda:self.change_setting('limit',min(100000,self.limit*2)),enabled=idle)
        self.text(f'Seed: {self.seed}',x+244,405,16)
        self.btn('-', (x+362,401,32,30),lambda:self.change_setting('seed',self.seed-1),enabled=idle)
        self.btn('+', (x+400,401,32,30),lambda:self.change_setting('seed',self.seed+1),enabled=idle)
        self.text(f'Speed: {self.speed} states/sec',x,442,16)
        self.btn('-', (x+215,437,32,30),lambda:self.change_setting('speed',max(1,self.speed//2)))
        self.btn('+', (x+253,437,32,30),lambda:self.change_setting('speed',min(10000,self.speed*2)))
        self.btn('Start search',(x,477,236,41),self.start,True,idle)
        self.btn('Resume' if self.paused else 'Pause',(x+244,477,236,41),lambda:setattr(self,'paused',not self.paused),enabled=bool(self.gen))
        self.text('LIVE PERFORMANCE',x,535,14,MUTED)
        status=self.result.status if self.result else 'PAUSED' if self.paused else 'SEARCHING' if self.gen else 'READY'
        self.text(status,x,554,24,TEAL if status=='SUCCESS' else AMBER if status=='STEP LIMIT' else FG)
        s=self.stats; res=self.result
        metrics=[('States examined',s.examined),('Unique states',len(s.unique)),('Peak frontier',s.max_frontier),('Generated',s.generated),('Solution moves',res.moves if res and res.status=='SUCCESS' else '-'),('Solution cost',res.cost if res and res.status=='SUCCESS' else '-'),('Compute time',f'{s.seconds*1000:.2f} ms'),('IDS depth',s.depth_limit if self.algorithm==ALGORITHMS[7] else '-')]
        for i,(label,value) in enumerate(metrics):
            mx=x+(i%2)*244; my=592+(i//2)*36
            self.text(label,mx,my,14,MUTED); self.text(value,mx+126,my-1,18)

    def draw_compare(self):
        self.text('Performance comparison',32,98,32)
        self.text('All measurements are from actual runs. Blocked-map rows are intentional step-limit examples.',32,142,18,MUTED)
        headers=[('Algorithm',32),('Map',278),('Status',478),('Examined',612),('Unique',704),('Moves',791),('Cost',865),('Depth',935),('ms',1010)]
        self.box((24,181,1132,36),PANEL,5)
        for label,x in headers: self.text(label,x,191,14,MUTED)
        rows=self.history[self.scroll:self.scroll+14]
        for i,row in enumerate(rows):
            y=220+i*34; self.box((24,y,1132,32),'#192733' if i%2==0 else '#202e3a',4)
            vals=[row['Algorithm'],row['Map'],row['Status'],row['States examined'],row['Unique states'],row['Solution moves'],row['Solution cost'],row['Depth limit'],row['Search time (ms)']]
            for j,((_,x),v) in enumerate(zip(headers,vals)):
                color=TEAL if j==2 and v=='SUCCESS' else AMBER if j==2 and v=='STEP LIMIT' else FG
                self.text(v,x,y+7,14,color)
        if not self.history: self.text('No results yet. Run one experiment, or click Run all 24.',32,240,20,MUTED)
        self.text(f'Showing {min(self.scroll+1,len(self.history))}-{min(self.scroll+14,len(self.history))} of {len(self.history)} rows',32,706,16,MUTED)
        self.btn('Previous page',(700,700,140,38),lambda:setattr(self,'scroll',max(0,self.scroll-14)),enabled=self.scroll>0)
        self.btn('Next page',(850,700,140,38),lambda:setattr(self,'scroll',min(max(0,len(self.history)-14),self.scroll+14)),enabled=self.scroll+14<len(self.history))
        self.btn('Save screenshot',(1000,700,150,38),self.screenshot)

    def draw(self):
        self.screen.fill(BG); self.buttons=[]
        self.text('Smart Cleaning Robot',32,18,32)
        self.text('AI / ML Lab',32,57,14,MUTED)
        idle=not self.gen and not self.replay
        self.btn('Prev run',(473,24,93,38),lambda:self.load_run(self.run_index-1 if self.run_index>=0 else 0),enabled=idle and not self.compare)
        self.btn('Next run',(574,24,93,38),lambda:self.load_run(self.run_index+1),enabled=idle and not self.compare)
        self.text(f'Run {self.run_index+1:02d}/24' if self.run_index>=0 else 'Custom',680,34,16,MUTED)
        self.btn('Run all 24',(785,24,112,38),self.all_runs,enabled=idle)
        self.btn('Simulator' if self.compare else 'Compare results',(908,24,158,38),lambda:setattr(self,'compare',not self.compare),active=self.compare)
        self.btn('Quit',(1078,24,74,38),lambda:pg.event.post(pg.event.Event(pg.QUIT)))
        if self.compare: self.draw_compare()
        else: self.draw_main()
        self.box((24,777,1132,32),'#243542',6)
        self.text(self.message,36,782,16)
        pg.display.flip()

    def run(self):
        running=True
        while running:
            dt=self.clock.tick(60)/1000
            for event in pg.event.get():
                if event.type==pg.QUIT: running=False
                elif event.type==pg.KEYDOWN:
                    if event.key==pg.K_ESCAPE: running=False
                    elif event.key==pg.K_SPACE and not self.compare:
                        if self.gen: self.paused=not self.paused
                        else: self.start()
                    elif event.key==pg.K_F12: self.screenshot()
                elif event.type==pg.MOUSEWHEEL and self.compare:
                    self.scroll=max(0,min(max(0,len(self.history)-14),self.scroll-event.y*3))
                elif event.type==pg.MOUSEBUTTONDOWN:
                    x,y=event.pos
                    if event.button==1:
                        for rect,callback in self.buttons:
                            if rect.collidepoint(x,y): callback(); break
                        else:
                            if not self.compare and GX<=x<GX+COLS*CELL and GY<=y<GY+ROWS*CELL:
                                self.edit((y-GY)//CELL,(x-GX)//CELL)
                    elif event.button==3 and not self.compare and GX<=x<GX+COLS*CELL and GY<=y<GY+ROWS*CELL:
                        self.edit((y-GY)//CELL,(x-GX)//CELL,True)
            self.update(dt); self.draw()
        pg.quit()

if __name__ == '__main__': App().run()
