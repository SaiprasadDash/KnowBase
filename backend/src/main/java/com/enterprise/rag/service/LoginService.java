package com.enterprise.rag.service;

import com.enterprise.rag.dto.LoginRequestDTO;
import com.enterprise.rag.dto.LoginResponseDTO;

public interface LoginService {

    LoginResponseDTO login(LoginRequestDTO request);

}
