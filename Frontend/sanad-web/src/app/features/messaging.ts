import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-messaging',
  imports: [FormsModule, Feedback],
  templateUrl: './messaging.html',
})
export class MessagingPage extends Feature {
  readonly conversations = signal<Item[]>([]);
  readonly messages = signal<Item[]>([]);
  chat = { participantSub: '', conversationId: '', content: '' };

  async refresh(): Promise<void> {
    const page = await this.api.get<{ content: Item[] }>('/api/messaging/conversations?page=0&size=20');
    this.conversations.set(page.content);
    if (this.chat.conversationId) {
      const messages = await this.api.get<{ content: Item[] }>(
        `/api/messaging/conversations/${this.chat.conversationId}/messages?page=0&size=50`);
      this.messages.set(messages.content.sort((a, b) => String(a['sentAt']).localeCompare(String(b['sentAt']))));
    }
  }
  createConversation(): void { void this.run('Conversation créée.', async () => {
    const created = await this.api.post<Item>('/api/messaging/conversations', { participantSub: this.chat.participantSub });
    this.chat.conversationId = String(created['id'] || ''); this.chat.participantSub = ''; return created;
  }); }
  sendMessage(): void {
    void this.run('Message envoyé.', async () => {
      const sent = await this.api.post(`/api/messaging/conversations/${this.chat.conversationId}/messages`, { content: this.chat.content });
      this.chat.content = ''; return sent;
    });
  }
  /** L'autre participant de la conversation. */
  other(item: Item): string {
    return this.shortId(item['participantOneSub'] === this.auth.subject() ? item['participantTwoSub'] : item['participantOneSub']);
  }
  selectConversation(id: unknown): void {
    this.chat.conversationId = String(id || '');
    this.messages.set([]);
    void this.load();
  }
}
