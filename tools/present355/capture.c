#define _GNU_SOURCE
#include <SDL3/SDL.h>
#include <vulkan/vulkan.h>
#include <xcb/xcb.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static xcb_connection_t *conn;
static xcb_window_t target;
static unsigned frame;
#define REQUIRE(c) do {if(!(c)){fprintf(stderr,"capture refused line %d\n",__LINE__);exit(19);}}while(0)
/* Capture the visible portion of a full-window ZPixmap, before forwarding.
 * No pixels from other windows or row padding are retained. */
#include <pthread.h>
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static unsigned char sent[144][192*4];
static unsigned serial;
static pthread_cond_t ready=PTHREAD_COND_INITIALIZER;
xcb_void_cookie_t xcb_put_image(xcb_connection_t *c,uint8_t format,xcb_drawable_t d,xcb_gcontext_t gc,
 uint16_t w,uint16_t h,int16_t x,int16_t y,uint8_t left,uint8_t depth,uint32_t len,const uint8_t *data){
 typeof(&xcb_put_image) next=dlsym(RTLD_NEXT,"xcb_put_image");
 REQUIRE(next);
 pthread_mutex_lock(&lock);
 bool ours=target && d==target && format==XCB_IMAGE_FORMAT_Z_PIXMAP && !x && !y && !left &&
    depth==24 && h==144 && w>=192 && len==(uint32_t)w*h*4 && data;
 if(ours)
  for(unsigned j=0;j<h;j++)memcpy(sent[j],data+j*w*4,sizeof(sent[j]));
 pthread_mutex_unlock(&lock);
 xcb_void_cookie_t cookie=next(c,format,d,gc,w,h,x,y,left,depth,len,data);
 if(ours){
  /* One reply on the presenting connection orders the PutImage before
   * the observer requests GetImage on its separate connection. */
  xcb_get_input_focus_reply_t *reply=xcb_get_input_focus_reply(c,xcb_get_input_focus(c),NULL);
  REQUIRE(reply);
  free(reply);
  pthread_mutex_lock(&lock);
  serial++;
  pthread_cond_signal(&ready);
  pthread_mutex_unlock(&lock);
 }
 return cookie;
}
static bool wait_for_put(unsigned prev){
 struct timespec deadline;
 REQUIRE(!clock_gettime(CLOCK_REALTIME,&deadline));
 deadline.tv_sec++;
 pthread_mutex_lock(&lock);
 while(serial==prev)
  if(pthread_cond_timedwait(&ready,&lock,&deadline))break;
 bool ok=serial==prev+1;
 pthread_mutex_unlock(&lock);
 return ok;
}
static unsigned current_serial(void){
 pthread_mutex_lock(&lock);
 unsigned v=serial;
 pthread_mutex_unlock(&lock);
 return v;
}
static bool matches(const unsigned char *p,unsigned prev){
 pthread_mutex_lock(&lock);
 bool ok=serial==prev+1;
 for(unsigned j=0;ok && j<144;j++)
  for(unsigned i=0;i<192;i++)
   if(memcmp(sent[j]+i*4,p+(j*192+i)*4,3)){ok=false;break;}
 pthread_mutex_unlock(&lock);
 return ok;
}
bool SDL_CreateWindowAndRenderer(const char *title,int w,int h,SDL_WindowFlags flags,SDL_Window **window,SDL_Renderer **renderer){
 typeof(&SDL_CreateWindowAndRenderer) create=dlsym(RTLD_NEXT,"SDL_CreateWindowAndRenderer");
 REQUIRE(create && !conn && w>0 && h>0);
 REQUIRE(create(title,192,144,flags,window,renderer));
 REQUIRE(!strcmp(SDL_GetRendererName(*renderer),"vulkan"));
 VkPhysicalDevice gpu=SDL_GetPointerProperty(SDL_GetRendererProperties(*renderer),SDL_PROP_RENDERER_VULKAN_PHYSICAL_DEVICE_POINTER,NULL);
 REQUIRE(gpu);
 VkPhysicalDeviceProperties info;
 vkGetPhysicalDeviceProperties(gpu,&info);
 REQUIRE(info.vendorID==0x1002 && (info.deviceID==0x13fd || info.deviceID==0x13fe));
 conn=xcb_connect(NULL,NULL);
 pthread_mutex_lock(&lock);
 target=SDL_GetNumberProperty(SDL_GetWindowProperties(*window),SDL_PROP_WINDOW_X11_WINDOW_NUMBER,0);
 pthread_mutex_unlock(&lock);
 REQUIRE(!xcb_connection_has_error(conn) && target);
 fprintf(stderr,"SDL Vulkan %04x:%04x\n",info.vendorID,info.deviceID);
 return true;
}
bool SDL_RenderPresent(SDL_Renderer *renderer){
 typeof(&SDL_RenderPresent) present=dlsym(RTLD_NEXT,"SDL_RenderPresent");
 REQUIRE(conn && present && SDL_FlushRenderer(renderer));
 fprintf(stderr,"READY %u\n",frame);
 unsigned prev=current_serial();
 REQUIRE(getchar()=='G' && present(renderer));
 REQUIRE(wait_for_put(prev));
 int c;
 for(unsigned attempt=0;;attempt++){
 REQUIRE(attempt<20);
 if(attempt)SDL_Delay(10);
 xcb_get_image_reply_t *r=xcb_get_image_reply(conn,xcb_get_image(conn,XCB_IMAGE_FORMAT_Z_PIXMAP,target,0,0,192,144,~0u),NULL);
 REQUIRE(r && r->depth==24 && xcb_get_image_data_length(r)==192*144*4);
 unsigned char *p=xcb_get_image_data(r);
 if(!matches(p,prev)){free(r);continue;}
 fprintf(stderr,"VISIBLE %u %u\n",frame,attempt);
 for(int i=0;i<192*144*4;i+=4){unsigned char t=p[i];p[i]=p[i+2];p[i+2]=t;p[i+3]=255;}
 REQUIRE(fwrite(p,1,192*144*4,stdout)==192*144*4 && !fflush(stdout));
 free(r);
 fprintf(stderr,"SAMPLE %u\n",frame);
 c=getchar();
 if(c!='R')break;
 }
 frame++;
 REQUIRE(c=='N'||c=='Q');
 if(c=='Q'){
  xcb_disconnect(conn);conn=NULL;
  SDL_Event ev={.type=SDL_EVENT_QUIT};
  REQUIRE(SDL_PushEvent(&ev));
 }
 return true;
}
/* Fixed replay time for calls from the executable. */
Uint64 SDL_GetTicksNS(void){
 return (Uint64)(frame+1)*50000000u;
}
