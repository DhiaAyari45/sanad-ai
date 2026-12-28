import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpInterceptorFn, HttpHeaders } from '@angular/common/http';
import { firstValueFrom, from, switchMap } from 'rxjs';
import { AuthService } from './auth';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const auth = inject(AuthService);
  if (!request.url.startsWith('/api/')) return next(request);
  return from(auth.token()).pipe(switchMap(token => next(token
    ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : request)));
};

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  get<T>(url: string): Promise<T> { return firstValueFrom(this.http.get<T>(url)); }
  post<T>(url: string, body: object, idempotencyKey?: string): Promise<T> {
    const headers = idempotencyKey ? new HttpHeaders({ 'Idempotency-Key': idempotencyKey }) : undefined;
    return firstValueFrom(this.http.post<T>(url, body, { headers }));
  }
  patch<T>(url: string, body: object): Promise<T> { return firstValueFrom(this.http.patch<T>(url, body)); }
  put<T>(url: string, body: object): Promise<T> { return firstValueFrom(this.http.put<T>(url, body)); }
  delete(url: string): Promise<void> { return firstValueFrom(this.http.delete<void>(url)); }
  upload<T>(url: string, file: File): Promise<T> {
    const data = new FormData(); data.append('file', file);
    return firstValueFrom(this.http.post<T>(url, data));
  }
  download(url: string): Promise<Blob> { return firstValueFrom(this.http.get(url, { responseType: 'blob' })); }
}
