/* SPDX-License-Identifier: MIT */
#ifndef AMDGPU_COMPUTE122_H
#define AMDGPU_COMPUTE122_H
bool compute122_active(struct amdgpu_device *adev);
int compute122_register(struct amdgpu_device *adev);
void compute122_stop(struct amdgpu_device *adev);
#endif
