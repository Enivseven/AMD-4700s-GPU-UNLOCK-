#include <pipeline.h>
#include <net.h>
#include <gpu.h>
#include <layer.h>
#include <command.h>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <algorithm>
#include <vector>
#include <fstream>
static int run(const char *mode) {
    bool cpu=!strcmp(mode,"cpu"), sw=!strcmp(mode,"software");
    bool bc=!strcmp(mode,"bc250");
    if (!cpu && !sw && !bc && strcmp(mode,"4700s")) return 2;
    ncnn::Net net;
    auto &o=net.opt;
    o.num_threads=1;
    o.use_subgroup_ops=o.use_shader_local_memory=o.use_cooperative_matrix=false;
    o.use_sgemm_convolution=o.use_winograd_convolution=false;
    o.use_fp16_uniform=o.use_int8_uniform=false;
    o.use_vulkan_compute=!cpu;
    o.use_fp16_storage=o.use_fp16_packed=o.use_fp16_arithmetic=false;
    o.use_int8_storage=o.use_int8_packed=o.use_int8_arithmetic=false;
    if(!cpu){
        if(ncnn::get_gpu_count()!=1)return 3;
        const auto &info=ncnn::get_gpu_info(0);
        printf("device=%04x:%04x %s\n",info.vendor_id(),info.device_id(),info.device_name());
        if(sw ? !strstr(info.device_name(),"llvmpipe") : (info.vendor_id()!=0x1002 || info.device_id()!=(bc?0x13feu:0x13fdu)))return 4;
        if (!bc && !sw) {
            printf("compute=%u transfer=%u unified=%d\n",info.compute_queue_family_index(),info.transfer_queue_family_index(),int(info.unified_compute_transfer_queue()));
            if (info.compute_queue_family_index()!=0 || info.transfer_queue_family_index()!=0 ||
                !info.unified_compute_transfer_queue()) return 16;
        }
        net.set_vulkan_device(0);
    }
    if(net.load_param_bin("squeezenet_v1.1.param.bin") || net.load_model("squeezenet_v1.1.bin"))return 5;
    if(net.input_indexes().size()!=1 || net.output_indexes().size()!=1)return 6;
    int ni=net.input_indexes()[0],no=net.output_indexes()[0];
    std::vector<unsigned char> data(227*227*3);
    std::ifstream input("scene.bgr",std::ios::binary);
    if(!input.read((char*)data.data(),data.size()))return 7;
    ncnn::Mat in=ncnn::Mat::from_pixels(data.data(),ncnn::Mat::PIXEL_BGR,227,227);
    const float means[]={104,117,123};
    in.substract_mean_normalize(means,nullptr);
    ncnn::Mat out;
    if(!cpu && (!o.use_vulkan_compute || !net.vulkan_device()))return 9;
    size_t supported=0;
    for(auto *layer:net.layers()) if(layer->support_vulkan) ++supported;
    printf("layers=%zu Vulkan-capable=%zu\n",net.layers().size(),supported);
    if(!cpu && supported==0)return 9;
    if(cpu){
        auto ex=net.create_extractor();
        if(ex.input(ni,in) || ex.extract(no,out))return 8;
    }else{
        if(!o.use_vulkan_compute || !net.vulkan_device())return 9;
        auto *dev=net.vulkan_device();
        ncnn::VkBlobAllocator blob(dev);
        ncnn::VkStagingAllocator staging(dev);
        auto opt=o;
        opt.blob_vkallocator=opt.workspace_vkallocator=&blob;
        opt.staging_vkallocator=&staging;
        auto ex=net.create_extractor();
        ex.set_blob_vkallocator(&blob);
        ex.set_workspace_vkallocator(&blob);
        ex.set_staging_vkallocator(&staging);
        ncnn::VkMat src,dst;
        ex.set_light_mode(false);
        {
            ncnn::VkCompute cmd(dev);
            cmd.record_upload(in,src,opt);
            if(src.empty() || cmd.submit_and_wait() || ex.input(ni,src)) return 10;
            puts("input upload complete");
        }
        ncnn::VkMat activations;
        ncnn::Pipeline pool(dev);
        pool.set_local_size_xyz(32,1,1);
        std::vector<uint32_t> code;
        const char* shader=R"pool(#version 450
layout(local_size_x=32,local_size_y=1,local_size_z=1) in;
layout(binding=0,std430) readonly buffer Source { vec4 src[]; };
layout(binding=1,std430) writeonly buffer OutputData { vec4 dst[]; };
void main() {
    uint i=gl_GlobalInvocationID.x;
    if(i>=250u) return;
    vec4 sum=vec4(0.0);
    for(uint j=0u;j<256u;++j) sum+=src[i*256u+j];
    dst[i]=sum*(1.0/256.0);
}
)pool";
        if(ncnn::compile_spirv_module(shader,opt,code) || code.empty() ||
           pool.create(code.data(),code.size()*sizeof(uint32_t),{})) return 21;
        int index=0;
        for(auto *layer:net.layers()){
            ++index;
            if(!layer->support_vulkan || layer->tops.empty())return 17;
            int top=layer->tops.front();
            if(top==ni)continue;
            ncnn::VkCompute cmd(dev);
            ncnn::VkMat result;
            if(index==74){
                if(layer->typeindex!=21 || top!=81 || layer->bottoms.size()!=1 ||
                   layer->bottoms[0]!=80 || activations.empty() ||
                   activations.dims!=3 || activations.w!=16 || activations.h!=16 ||
                   activations.c!=250 || activations.cstep!=256 ||
                   activations.elempack!=4 || activations.elemsize!=16)return 22;
                result=ncnn::VkMat(250,size_t(16),4,&blob);
                if(result.empty())return 23;
                std::vector<ncnn::VkMat> buffers={activations,result};
                cmd.record_pipeline(&pool,buffers,{},result);
                puts("Vulkan average pool 256 samples per packed channel");
            } else if(ex.extract(top,result,cmd) || result.empty())return 18;
            printf("layer=%d blob=%d shape=%dx%dx%d pack=%d submit\n",index,top,result.w,result.h,result.c,result.elempack);
            if(cmd.submit_and_wait())return 19;
            if(index==73 && top==80)activations=result;
            if(index==74 && ex.input(top,result))return 24;
            if(top==no)dst=result;
            printf("layer=%d complete\n",index);
        }
        if(dst.empty())return 20;
        ncnn::VkCompute cmd(dev);
        cmd.record_download(dst,out,opt);
        if(cmd.submit_and_wait())return 11;
    }
    if(out.empty() || out.total()*out.elempack!=1000 || out.elemsize!=sizeof(float)*out.elempack)return 12;
    const float *p=out;
    float sum=0;
    for(int i=0;i<1000;i++){
        if(!std::isfinite(p[i]) || p[i]<0 || p[i]>1)return 13;
        sum+=p[i];
    }
    if(fabs(sum-1)>0.001)return 14;
    printf("%s probabilities=1000 sum=%.8f top=%td\n",mode,sum,std::max_element(p,p+1000)-p);
    std::ofstream file(std::string(mode)+".f32",std::ios::binary);
    file.write((const char*)p,4000);
    return file.good()?0:15;
}
int main(int argc,char **argv){
    if(argc!=2)return 2;
    setbuf(stdout,nullptr);
    int rc=run(argv[1]);
    if(strcmp(argv[1],"cpu"))ncnn::destroy_gpu_instance();
    return rc;
}
