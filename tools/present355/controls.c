#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <time.h>
#include <unistd.h>
static SDL_Window *window;
static unsigned frame;
static const char moves[]="wasd ";
static SDL_Scancode codes[]={SDL_SCANCODE_W,SDL_SCANCODE_A,SDL_SCANCODE_S,SDL_SCANCODE_D,SDL_SCANCODE_SPACE};
static char held;
static SDL_AtomicInt choice,quit;
static bool filter(void *unused,SDL_Event *e){
 if(e->type==SDL_EVENT_QUIT || e->type==SDL_EVENT_WINDOW_CLOSE_REQUESTED){
    SDL_SetAtomicInt(&quit,1);return true;
 }
 if(e->type!=SDL_EVENT_KEY_DOWN && e->type!=SDL_EVENT_KEY_UP)return true;
 if(e->type==SDL_EVENT_KEY_DOWN && !e->key.repeat && SDL_GetKeyboardFocus()==window){
    if(e->key.key==SDLK_ESCAPE)SDL_SetAtomicInt(&quit,1);
    for(int i=0;i<4;i++)if(e->key.scancode==codes[i])SDL_SetAtomicInt(&choice,moves[i]);
 }
 return false;
}
bool SDL_SetWindowRelativeMouseMode(SDL_Window *w,bool enabled){
 if(!enabled)return true;
 window=w;
 SDL_SetEventEnabled(SDL_EVENT_MOUSE_MOTION,false);
 SDL_SetEventEnabled(SDL_EVENT_MOUSE_BUTTON_DOWN,false);
 SDL_SetEventEnabled(SDL_EVENT_MOUSE_BUTTON_UP,false);
 SDL_SetEventFilter(filter,NULL);
 return SDL_SetWindowResizable(w,false)&&SDL_SetWindowTitle(w,"4700S | WoodenEye");
}
static SDL_AppEvent_func app_event;
static SDL_AppIterate_func app_iterate;
static SDL_AppResult deliver(void *state,char c,bool down){
 SDL_Event e; memset(&e,0,sizeof(e)); e.key.which=0;
 e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;
 e.key.key=c;e.key.scancode=codes[strchr(moves,c)-moves];e.key.down=down;
 return app_event(state,&e);
}
static SDL_AppResult system_event(void *state,SDL_Event *e){
 if(e->type==SDL_EVENT_KEY_DOWN || e->type==SDL_EVENT_KEY_UP ||
    e->type==SDL_EVENT_MOUSE_MOTION || e->type==SDL_EVENT_MOUSE_BUTTON_DOWN ||
    e->type==SDL_EVENT_KEYBOARD_REMOVED || e->type==SDL_EVENT_MOUSE_REMOVED)
     return SDL_APP_CONTINUE;
 return app_event(state,e);
}
static SDL_AppResult advance(void *state){
 if(SDL_GetAtomicInt(&quit))return SDL_APP_SUCCESS;
 if(frame==1||frame==3||frame==5||frame==7||frame==8||frame==40||frame==72||frame==100){
    if(held && deliver(state,held,false)!=SDL_APP_CONTINUE)return SDL_APP_FAILURE;
    held=frame==1?'w':frame==3?'a':frame==7?' ':frame==8?'d':frame==40?'s':frame==72?'a':frame==100?'w':0;
    if(held && deliver(state,held,true)!=SDL_APP_CONTINUE)return SDL_APP_FAILURE;
    fprintf(stderr,"MOVE %u %d\n",frame,held);
 }
 frame++;
 return app_iterate(state);
}
int SDL_EnterAppMainCallbacks(int argc,char **argv, SDL_AppInit_func init, SDL_AppIterate_func iterate,
                              SDL_AppEvent_func event, SDL_AppQuit_func done){
 typeof(&SDL_EnterAppMainCallbacks) next=dlsym(RTLD_NEXT,"SDL_EnterAppMainCallbacks");
 if(!next)return 1;
 app_event=event;app_iterate=iterate;
 return next(argc,argv,init,advance,system_event,done);
}
