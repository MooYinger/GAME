import sys
import pygame
import random

pygame.init()

#初始化游戏屏幕
screen=pygame.display.set_mode((1000,600))   #设置窗口大小   
pygame.display.set_caption("Panda Crash Bugs") #题目

#音效初始化
pygame.mixer.init()
pygame.mixer.music.load("music/bg.mp3")  
pygame.mixer.music.set_volume(0.2)
pygame.mixer.music.play()
sound=pygame.mixer.Sound("music/money.mp3")
soundud=pygame.mixer.Sound("music/updown.mp3")
soundlr=pygame.mixer.Sound("music/leftright.mp3")
soundud.set_volume(0.9)
soundlr.set_volume(0.9)
sound.set_volume(0.9)
#定义
score=0
every=0
grade=4
#游戏背景
front_behind=pygame.image.load("image/background.png").convert()
background=pygame.image.load("image/bgp.jpg").convert()
#读取历史最高分
with open("history.txt") as f:
    bestScore=f.read()
    bestScore=int(bestScore)
    
class Panda():
    
    #构造函数
    def __init__(self,screen):
        
        self.screen=screen    #熊猫要绘制到什么地方
        self.images=pygame.image.load('image/pandaright.png')
        self.image=pygame.transform.scale(self.images,(150,150))  #调整图片大小
        
        #位置
        self.rect=self.image.get_rect()
        self.screen_rect=screen.get_rect()
        self.rect.centerx=540  #x坐标
        self.rect.centery=60  #y坐标
        
        #状态参数
        self.strength=0
        self.moving_up=False
        self.moving_down=False
        self.moving_crash=False
        self.act_fall=False
    
    def left(self):
        if self.rect.centerx==240 or self.rect.centerx==540 or self.rect.centerx==840: 
            self.rect.centerx-=110
            self.images=pygame.image.load('image/pandaleft.png')
        elif self.rect.centerx==430 or self.rect.centerx==730:
            self.rect.centerx-=190
            self.images=pygame.image.load('image/pandaright.png')
        self.image=pygame.transform.scale(self.images,(150,150))
        
    def right(self):
        if self.rect.centerx==130 or self.rect.centerx==430 or self.rect.centerx==730: 
            self.rect.centerx+=110
            self.images=pygame.image.load('image/pandaright.png')
        elif self.rect.centerx==240 or self.rect.centerx==540:
            self.rect.centerx+=190
            self.images=pygame.image.load('image/pandaleft.png')
        self.image=pygame.transform.scale(self.images,(150,150))

    def up(self):
        if self.moving_up and self.rect.centery>0:
            self.rect.centery-=1
        
    def down(self):
        if self.moving_down and self.rect.centery<600:
            self.rect.centery+=1
    def crash(self):
        if self.moving_crash and self.rect.centery<600:
            self.rect.centery+=1
    def away(self):
        if self.rect.centerx==130:
            self.rect.centerx=100
        if self.rect.centerx==240 and self.rect.centerx==430:
            self.rect.centerx=335
        if self.rect.centerx==540 and self.rect.centerx==730:
            self.rect.centerx=635
        if self.rect.centerx==840:
            self.rect.centerx=870
        self.images=pygame.image.load('image/pandafall.png')
        self.image=pygame.transform.scale(self.images,(150,150))
    def fall(self):
        if self.act_fall:
            self.rect.centery+=2
        
    #画图方法
    def drawPanda(self):
        self.screen.blit(self.image,self.rect)


class Bug():
    def __init__(self,screen):
        self.screen=screen
        self.images=pygame.image.load('image/bluebugright.png')
        self.image=pygame.transform.scale(self.images,(100,100))  #调整图片大小
        
        #位置
        self.rect=self.image.get_rect()
        self.screen_rect=screen.get_rect()
        self.rect.centerx=540
        self.position=540
        self.rect.centery=700#y坐标
        
        #状态参数
        self.strength=1
        self.act_fall=False
        
    def move(self):
        self.rect.centery-=1
        
    def bore(self):
        self.act_fall=False
        x=random.randint(0, 6)
        y=random.randint(0, 3)
        if y==0:
            if x==0 or x==2 or x==4: 
                self.images=pygame.image.load('image/redbugleft.png')
            elif x==1 or x==3 or x==5: 
                self.images=pygame.image.load('image/redbugright.png')
        elif y==1:
            if x==0 or x==2 or x==4: 
                self.images=pygame.image.load('image/greenbugleft.png')
            elif x==1 or x==3 or x==5: 
                self.images=pygame.image.load('image/greenbugright.png')
        elif y==2:
            if x==0 or x==2 or x==4: 
                self.images=pygame.image.load('image/bluebugleft.png')
            elif x==1 or x==3 or x==5: 
                self.images=pygame.image.load('image/bluebugright.png')
        self.image=pygame.transform.scale(self.images,(100,100))
        if x==0:
            self.rect.centerx=145
            self.position=130
        elif x==2:
            self.rect.centerx=445
            self.position=430
        elif x==4:
            self.rect.centerx=745  
            self.position=730
        elif x==1:
            self.rect.centerx=240
            self.position=240
        elif x==3:
            self.rect.centerx=540
            self.position=540
        elif x==5:
            self.rect.centerx=840
            self.position=840
        self.rect.centery=650+100*y
        
    def away(self):
        if self.position==130:
            self.rect.centerx=120
            self.position=120
        if self.position==240 and self.position==430:
            self.rect.centerx=330
            self.position=330
        if self.position==540 and self.position==730:
            self.rect.centerx=630
            self.position=630
        if self.position==840:
            self.rect.centerx=865
            self.position=865
    
    def fall(self): 
        if self.act_fall:
            self.rect.centery+=2

    #画图方法
    def drawBug(self):
        self.screen.blit(self.image,self.rect)
#游戏标志
game_active=True   
while True: 
    #生成熊猫
    panda=Panda(screen) 
    #生成瓢虫
    bug=Bug(screen)
    if game_active==True:
        
        while True:
            screen.blit(background,(0,0))
            score=score+0.01
            every+=1

            #读取键盘和鼠标输入 
            for event in pygame.event.get(): 
                if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key==pygame.K_q):
                    pygame.quit()  
                    sys.exit()
                if  event.type==pygame.KEYDOWN:#交互
                    if event.key==pygame.K_a or event.key==pygame.K_LEFT or event.key==pygame.K_4:
                        panda.left()
                        soundlr.play()
                    if event.key==pygame.K_d or event.key==pygame.K_RIGHT or event.key==pygame.K_6:
                        panda.right()
                        soundlr.play()
                    if event.key==pygame.K_l or event.key==pygame.K_UP or event.key==pygame.K_2:
                        panda.moving_up=True
                        soundud.play()
                    if event.key==pygame.K_s or event.key==pygame.K_DOWN or event.key==pygame.K_8:
                        panda.moving_down=True
                        soundud.play()
                    if event.key==pygame.K_m or event.key==pygame.K_5:
                        panda.moving_crash=True
                        panda.strength=2
                        sound.play()
                elif event.type==pygame.KEYUP:
                    if event.key==pygame.K_l or event.key==pygame.K_UP or event.key==pygame.K_2:
                        panda.moving_up=False
                    if event.key==pygame.K_s or event.key==pygame.K_DOWN or event.key==pygame.K_8:
                        panda.moving_down=False
                    if event.key==pygame.K_m or event.key==pygame.K_5:
                        panda.moving_crash=False
                        panda.strength=0
            
            panda.up()
            panda.down()
            panda.crash()
            #chongzi
            if score<=125:
                grade=6
            elif score<=250:
                grade=4
            elif score<=500:
                grade=2
            else:
                grade=1
            if bug.rect.centery>0 and every>=grade:
                bug.move()
                every=0
            elif bug.rect.centery==0:
                bug.bore()

            if panda.rect.centerx==bug.position:
                if (panda.rect.bottom>bug.rect.top)and(panda.rect.bottom<bug.rect.bottom):
                    if panda.strength>bug.strength:
                        bug.away()
                        bug.act_fall=True
                    elif panda.strength<bug.strength:
                        panda.away()
                        panda.act_fall=True
                elif (panda.rect.top>bug.rect.top)and(panda.rect.top<bug.rect.bottom):
                    panda.away()
                    panda.act_fall=True

            if panda.rect.centery<650:
                panda.fall()
            if bug.rect.centery<650:
                bug.fall()
            if bug.rect.centery>=650:
                bug.bore()
            if panda.rect.centery>=650:
                panda.act_fall=False
                game_active=False
                break
            panda.drawPanda() 
            bug.drawBug()

            font2=pygame.font.SysFont('Arial',30) 
            text2=font2.render('SCORE:'+str(int(score)),False,"#c0392b") 
            screen.blit(text2,(850,50))
            
            pygame.display.flip()
            
    elif game_active==False:
        
        if int(score) >= bestScore:   #如果当前分数大于最高分
            bestScore=int(score)
            #写入历史最高记录中
            with open("history.txt",'w') as f:
                f.write(str(bestScore))
        screen.blit(front_behind,(0,0))
        font1=pygame.font.SysFont('Arial',50) 
        font2=pygame.font.SysFont('Arial',50) 
        text1=font1.render('Best Score:'+str(bestScore),False,"#c0392b")
        text2=font2.render('Your Score:'+str(int(score)),False,"#c0392b")
        screen.blit(text2,(600,500))
        screen.blit(text1,(300,500)) 
        pygame.display.flip()
    
        for event in pygame.event.get(): 
            if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key==pygame.K_q): 
                pygame.quit() 
                sys.exit()  
            elif event.type==pygame.KEYDOWN  and event.key==pygame.K_SPACE:  #如果按下空格键
                game_active=True
                score=0